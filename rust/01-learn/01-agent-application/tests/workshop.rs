use strands::testing::{MockModel, MockTurn};
use strands::{Agent, ContentBlock, InvokeOptions, Tool, ToolUseBlock};
use strands_rust_agent_application::application::{
    FieldKind, UiComponent, escalation_form, example_status_components, format_ui_action,
    parse_ui_action,
};
use strands_rust_agent_application::assembly::{Implementation, ModelProvider};
use strands_rust_agent_application::production::{
    HealthReport, ModelProfile, ProfileCriteria, ReleaseDecision, ReleaseEvidence, RuntimeConfig,
    SupportRole, choose_qualified_profile, evaluate_profile, evaluate_release, tool_allowed,
    validate_agentcore_ping_response, validate_chat_response, validate_health_response,
    validate_readiness_response,
};
use strands_rust_agent_application::{
    CreateSupportCase, LookupOrder, ORDER_ID, OrderRecord, SYSTEM_PROMPT, SupportCase,
    TriageSummary, checkpoint_summary, create_support_case, lookup_order, normalize_order_id,
};

#[test]
fn docker_image_includes_every_advertised_runtime_provider() {
    let dockerfile = include_str!("../Dockerfile");

    assert!(dockerfile.contains("--features bedrock,anthropic,openai"));
    assert!(dockerfile.contains("EXPOSE 8000 8080"));
}

#[tokio::test]
async fn typed_tool_returns_the_known_order() {
    let record = lookup_order("ord 123".to_owned()).await.unwrap();

    assert_eq!(
        record,
        OrderRecord {
            order_id: ORDER_ID.to_owned(),
            customer: "Riley".to_owned(),
            status: "in transit".to_owned(),
            expected_delivery: "Friday".to_owned(),
            next_action:
                "Wait for the carrier update; contact support if it has not arrived by Saturday."
                    .to_owned(),
        }
    );
    assert_eq!(LookupOrder.name(), "lookup_order");
    assert!(LookupOrder.tool_spec().input_schema.is_some());
    assert_eq!(normalize_order_id(" ORD_123 "), ORDER_ID);
    assert_eq!(
        checkpoint_summary(ORDER_ID).await.unwrap(),
        "ORD-123 is in transit and is expected Friday."
    );
}

#[tokio::test]
async fn support_case_tool_matches_the_shared_fixture() {
    let support_case =
        create_support_case("ord 123".to_owned(), "  Package has not moved  ".to_owned())
            .await
            .unwrap();

    assert_eq!(
        support_case,
        SupportCase {
            case_id: "CASE-123".to_owned(),
            order_id: ORDER_ID.to_owned(),
            status: "open".to_owned(),
            reason: "Package has not moved".to_owned(),
        }
    );
    assert_eq!(CreateSupportCase.name(), "create_support_case");
    assert!(
        create_support_case("ORD-999".to_owned(), "Package is late".to_owned())
            .await
            .is_err()
    );
    assert!(
        create_support_case(ORDER_ID.to_owned(), "   ".to_owned())
            .await
            .is_err()
    );
}

#[tokio::test]
async fn agent_runs_the_tool_with_a_scripted_model() {
    let model = MockModel::from_turns([
        MockTurn::content([ContentBlock::from(ToolUseBlock::new(
            "lookup_order",
            "tool-use-1",
            serde_json::json!({"order_id": "ORD-123"}),
        ))]),
        MockTurn::text(
            "Riley, ORD-123 is in transit and expected Friday. Wait for the carrier update; \
             contact support if it has not arrived by Saturday.",
        ),
    ]);
    let observed_model = model.clone();
    let mut agent = Agent::builder()
        .model(model)
        .system_prompt(SYSTEM_PROMPT)
        .tools([LookupOrder])
        .printer(false)
        .build()
        .unwrap();

    let result = agent
        .invoke("Look up ORD-123 and give Riley the delivery date and next action.")
        .await
        .unwrap();

    assert_eq!(
        result.to_string(),
        "Riley, ORD-123 is in transit and expected Friday. Wait for the carrier update; \
         contact support if it has not arrived by Saturday."
    );
    assert_eq!(observed_model.requests().len(), 2);
    agent.shutdown().await.unwrap();
}

#[tokio::test]
async fn structured_output_deserializes_to_the_workshop_type() {
    let expected = TriageSummary {
        customer: "Riley".to_owned(),
        order_id: "ORD-123".to_owned(),
        status: "in transit".to_owned(),
        next_action:
            "Wait for the carrier update; contact support if it has not arrived by Saturday."
                .to_owned(),
    };
    let model =
        MockModel::from_turns([MockTurn::content([ContentBlock::from(ToolUseBlock::new(
            "strands_structured_output",
            "structured-output-1",
            serde_json::to_value(&expected).unwrap(),
        ))])]);
    let mut agent = Agent::builder()
        .model(model)
        .printer(false)
        .build()
        .unwrap();

    let actual: TriageSummary = agent
        .invoke_with(
            "Create the triage summary.",
            InvokeOptions::default().structured_output_schema::<TriageSummary>(),
        )
        .await
        .unwrap()
        .structured_output()
        .unwrap();

    assert_eq!(actual, expected);
    agent.shutdown().await.unwrap();
}

#[test]
fn ui_components_serialize_with_the_browser_contract() {
    let components = serde_json::to_value(example_status_components()).unwrap();

    assert_eq!(components[0]["type"], "status");
    assert_eq!(components[0]["order_id"], ORDER_ID);
    assert_eq!(components[0]["status"], "in transit");
    assert_eq!(components[0]["expected_delivery"], "Friday");
    assert_eq!(
        components[0]["next_action"],
        "Wait for the carrier update; contact support if it has not arrived by Saturday."
    );
    assert_eq!(components[1]["type"], "button");
    assert_eq!(components[1]["action"], "request_support");
    assert_eq!(components[1]["values"]["order_id"], ORDER_ID);

    let UiComponent::Form {
        action,
        submit,
        fields,
        ..
    } = escalation_form(ORDER_ID)
    else {
        panic!("expected a form");
    };
    assert_eq!(action, "create_support_case");
    assert_eq!(submit, "Create support case");
    assert_eq!(fields[0].kind, FieldKind::Text);
    assert_eq!(fields[0].value.as_deref(), Some(ORDER_ID));
    assert_eq!(fields[1].kind, FieldKind::Text);
}

#[test]
fn ui_actions_are_validated_before_the_agent_sees_them() {
    let values = [
        ("order_id".to_owned(), ORDER_ID.to_owned()),
        ("reason".to_owned(), "Package is late".to_owned()),
    ]
    .into_iter()
    .collect();
    let message = format_ui_action("create_support_case", &values).unwrap();
    let action = parse_ui_action(&message).unwrap().unwrap();

    assert_eq!(
        message,
        r#"[ui action] create_support_case {"order_id":"ORD-123","reason":"Package is late"}"#
    );
    assert_eq!(action.name, "create_support_case");
    assert_eq!(action.values["order_id"], "ORD-123");
    assert!(parse_ui_action("Where is ORD-123?").unwrap().is_none());
    assert!(parse_ui_action("[ui action] delete_everything {}").is_err());
    assert!(parse_ui_action("[ui action] request_support []").is_err());
    assert!(parse_ui_action(r#"[ui action] request_support {"order_id":123}"#).is_err());
}

#[test]
fn runtime_configuration_is_validated_without_mutating_the_process_environment() {
    let values = std::collections::HashMap::from([
        ("HOST", "0.0.0.0"),
        ("PORT", "8080"),
        ("MODEL_ID", "model-for-test"),
        ("SESSION_DIR", "/tmp/workshop-sessions"),
    ]);
    let config = RuntimeConfig::from_lookup(|name| values.get(name).map(ToString::to_string))
        .expect("valid runtime configuration");

    assert_eq!(config.address(), "0.0.0.0:8080");
    assert_eq!(config.implementation, Implementation::Harness);
    assert_eq!(config.model_provider, ModelProvider::Bedrock);
    assert_eq!(config.model_id, "model-for-test");
    assert_eq!(
        config.session_dir,
        std::path::PathBuf::from("/tmp/workshop-sessions")
    );
    assert!(
        RuntimeConfig::from_lookup(|name| { (name == "PORT").then(|| "not-a-port".to_owned()) })
            .is_err()
    );
}

#[test]
fn health_and_smoke_contracts_separate_liveness_from_readiness() {
    assert_eq!(HealthReport::live().status, "ok");
    assert!(HealthReport::ready(true, true).is_ready());
    assert!(!HealthReport::ready(true, false).is_ready());
    assert!(validate_health_response("HTTP/1.1 200 OK", r#"{"status":"ok"}"#).is_ok());
    assert!(validate_health_response("HTTP/1.1 503 Service Unavailable", "{}").is_err());
    assert!(
        validate_readiness_response(
            "HTTP/1.1 200 OK",
            r#"{"status":"ready","model_configured":true,"storage_ready":true}"#
        )
        .is_ok()
    );
    assert!(validate_agentcore_ping_response("HTTP/1.1 200 OK", r#"{"status":"Healthy"}"#).is_ok());
    assert!(
        validate_chat_response(
            "HTTP/1.1 200 OK",
            r#"{"text":"ready","ui":[{"type":"text","content":"ready"}]}"#
        )
        .is_ok()
    );
    assert!(validate_chat_response("HTTP/1.1 200 OK", r#"{"text":"missing ui"}"#).is_err());
}

#[test]
fn release_gate_requires_a_digest_tests_smoke_and_rollback_target() {
    let safe = ReleaseEvidence {
        image_digest: format!("sha256:{}", "a".repeat(64)),
        previous_image: "support-agent:previous".to_owned(),
        tests_passed: true,
        smoke_passed: true,
    };
    assert!(matches!(
        evaluate_release(&safe),
        ReleaseDecision::Promote { .. }
    ));

    let held = ReleaseEvidence {
        smoke_passed: false,
        ..safe
    };
    let ReleaseDecision::Hold { reasons } = evaluate_release(&held) else {
        panic!("failed smoke evidence must hold the release");
    };
    assert_eq!(reasons, ["smoke gate failed"]);

    let invalid_digest = ReleaseEvidence {
        image_digest: "sha256:not-a-content-digest".to_owned(),
        smoke_passed: true,
        ..held
    };
    let ReleaseDecision::Hold { reasons } = evaluate_release(&invalid_digest) else {
        panic!("an invalid digest must hold the release");
    };
    assert_eq!(reasons, ["candidate image is not pinned by digest"]);
}

#[test]
fn tool_authorization_is_deterministic_and_fail_closed() {
    assert!(tool_allowed(SupportRole::Viewer, "lookup_order"));
    assert!(!tool_allowed(SupportRole::Viewer, "create_support_case"));
    assert!(tool_allowed(SupportRole::Operator, "create_support_case"));
    assert!(!tool_allowed(SupportRole::Operator, "delete_database"));
}

#[test]
fn optimization_helper_uses_explicit_tradeoffs() {
    let profiles = [
        ModelProfile {
            name: "fast",
            quality: 7,
            latency_ms: 300,
            input_cost_per_million: 0.25,
            output_cost_per_million: 1.25,
        },
        ModelProfile {
            name: "balanced",
            quality: 9,
            latency_ms: 700,
            input_cost_per_million: 3.0,
            output_cost_per_million: 15.0,
        },
        ModelProfile {
            name: "premium",
            quality: 10,
            latency_ms: 500,
            input_cost_per_million: 8.0,
            output_cost_per_million: 24.0,
        },
    ];
    let criteria = ProfileCriteria {
        minimum_quality: 8,
        maximum_latency_ms: 750,
        maximum_estimated_cost: 0.007,
    };

    assert!(!evaluate_profile(&profiles[0], criteria, 1_200, 180).qualifies());
    assert!(evaluate_profile(&profiles[1], criteria, 1_200, 180).qualifies());
    assert!(!evaluate_profile(&profiles[2], criteria, 1_200, 180).qualifies());
    assert_eq!(
        choose_qualified_profile(&profiles, criteria, 1_200, 180)
            .unwrap()
            .name,
        "balanced"
    );
}
