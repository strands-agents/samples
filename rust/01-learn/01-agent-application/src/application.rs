use std::collections::BTreeMap;
use std::fmt;

#[cfg(feature = "live-model")]
use std::collections::HashMap;
#[cfg(feature = "live-model")]
use std::path::{Path, PathBuf};
#[cfg(feature = "live-model")]
use std::sync::{Arc, Mutex};

#[cfg(feature = "live-model")]
use axum::extract::State;
#[cfg(feature = "live-model")]
use axum::http::{HeaderMap, StatusCode};
#[cfg(feature = "live-model")]
use axum::response::IntoResponse;
#[cfg(feature = "live-model")]
use axum::routing::{get, post};
#[cfg(feature = "live-model")]
use axum::{Json, Router};
use schemars::JsonSchema;
use serde::{Deserialize, Serialize};
#[cfg(feature = "live-model")]
use serde_json::Value;
#[cfg(feature = "live-model")]
use strands::storage::{LocalFileStorage, Storage};
#[cfg(feature = "live-model")]
use strands::{Agent, SessionManager, tool_list};
#[cfg(feature = "live-model")]
use strands::{ToolError, tools};
#[cfg(feature = "live-model")]
use tokio::sync::Mutex as AsyncMutex;
#[cfg(feature = "live-model")]
use tower_http::services::{ServeDir, ServeFile};

use crate::ORDER_ID;
#[cfg(feature = "live-model")]
use crate::assembly::{WorkshopAgentOptions, create_workshop_agent};
#[cfg(feature = "live-model")]
use crate::production::{HealthReport, RuntimeConfig};
#[cfg(feature = "live-model")]
use crate::{CreateSupportCase, LookupOrder};

const UI_ACTION_PREFIX: &str = "[ui action] ";
#[cfg(any(feature = "live-model", test))]
const MAX_CHAT_MESSAGE_CHARS: usize = 4_000;
#[cfg(feature = "live-model")]
const UI_SYSTEM_PROMPT: &str =
    "You are a concise support-triage assistant inside an order-support application.

Always use lookup_order before discussing an order. Use create_support_case only after the
customer supplies a reason for escalation.

The application can render these typed components:
- status: the current order status, expected delivery, and next action
- text: a short supporting explanation
- form: collect an order id and escalation reason
- button: offer a useful next step

Prefer showing over telling. Call render_ui before your final reply whenever the user asks about an
order. Keep the final text to one or two short sentences and do not repeat every value already shown.

Messages beginning with [ui action] come from a form or button:
- request_support: render a create_support_case form, pre-filled with the order id
- create_support_case: call the tool with the submitted values, then render the result and status";
#[cfg(feature = "live-model")]
const INTERNAL_API_ERROR_MESSAGE: &str =
    "The agent hit an internal error. Please try that turn again.";

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, JsonSchema)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum UiComponent {
    Text {
        content: String,
    },
    Status {
        order_id: String,
        status: String,
        expected_delivery: String,
        next_action: String,
    },
    Form {
        title: String,
        action: String,
        #[serde(default = "default_submit")]
        submit: String,
        fields: Vec<FormField>,
    },
    Button {
        label: String,
        action: String,
        #[serde(default)]
        values: BTreeMap<String, String>,
    },
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
pub struct FormField {
    pub name: String,
    pub label: String,
    pub kind: FieldKind,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub options: Option<Vec<String>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub value: Option<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum FieldKind {
    Text,
    Select,
}

fn default_submit() -> String {
    "Submit".to_owned()
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct UiAction {
    pub name: String,
    pub values: BTreeMap<String, String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct UiActionError(String);

impl fmt::Display for UiActionError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(&self.0)
    }
}

impl std::error::Error for UiActionError {}

pub fn parse_ui_action(message: &str) -> Result<Option<UiAction>, UiActionError> {
    let Some(payload) = message.strip_prefix(UI_ACTION_PREFIX) else {
        return Ok(None);
    };
    let Some((name, raw_values)) = payload.split_once(' ') else {
        return Err(UiActionError(
            "UI actions must include an action name and a JSON object".to_owned(),
        ));
    };
    if name.is_empty() || name.chars().any(char::is_whitespace) {
        return Err(UiActionError(
            "UI action names must be non-empty and contain no spaces".to_owned(),
        ));
    }
    if !matches!(name, "request_support" | "create_support_case") {
        return Err(UiActionError(format!("unsupported UI action: {name}")));
    }
    let values = serde_json::from_str::<BTreeMap<String, String>>(raw_values).map_err(|_| {
        UiActionError("UI action values must be a JSON object containing strings".to_owned())
    })?;

    Ok(Some(UiAction {
        name: name.to_owned(),
        values,
    }))
}

pub fn format_ui_action(
    name: &str,
    values: &BTreeMap<String, String>,
) -> Result<String, UiActionError> {
    if !matches!(name, "request_support" | "create_support_case") {
        return Err(UiActionError(format!("unsupported UI action: {name}")));
    }
    let values = serde_json::to_string(values)
        .map_err(|error| UiActionError(format!("could not encode UI action: {error}")))?;
    Ok(format!("{UI_ACTION_PREFIX}{name} {values}"))
}

pub fn example_status_components() -> Vec<UiComponent> {
    vec![
        UiComponent::Status {
            order_id: ORDER_ID.to_owned(),
            status: "in transit".to_owned(),
            expected_delivery: "Friday".to_owned(),
            next_action:
                "Wait for the carrier update; contact support if it has not arrived by Saturday."
                    .to_owned(),
        },
        UiComponent::Button {
            label: "Contact support".to_owned(),
            action: "request_support".to_owned(),
            values: BTreeMap::from([("order_id".to_owned(), ORDER_ID.to_owned())]),
        },
    ]
}

pub fn escalation_form(order_id: &str) -> UiComponent {
    UiComponent::Form {
        title: "Contact support".to_owned(),
        action: "create_support_case".to_owned(),
        submit: "Create support case".to_owned(),
        fields: vec![
            FormField {
                name: "order_id".to_owned(),
                label: "Order ID".to_owned(),
                kind: FieldKind::Text,
                options: None,
                value: Some(order_id.to_owned()),
            },
            FormField {
                name: "reason".to_owned(),
                label: "Reason".to_owned(),
                kind: FieldKind::Text,
                options: None,
                value: None,
            },
        ],
    }
}

#[cfg(feature = "live-model")]
#[derive(Default)]
pub struct UiRenderer {
    components: Mutex<Vec<UiComponent>>,
}

#[cfg(feature = "live-model")]
#[tools]
impl UiRenderer {
    #[tool(description = "Show typed UI components below the assistant's short text reply.")]
    async fn render_ui(
        &self,
        /// Components to show in order.
        components: Vec<UiComponent>,
    ) -> Result<String, ToolError> {
        self.components
            .lock()
            .map_err(|_| ToolError::msg("UI renderer is unavailable"))?
            .extend(components);
        Ok("Shown to the user. Finish with one short plain-text sentence.".to_owned())
    }
}

#[cfg(feature = "live-model")]
impl UiRenderer {
    pub fn clear(&self) -> std::io::Result<()> {
        self.components
            .lock()
            .map_err(|_| std::io::Error::other("UI renderer is unavailable"))?
            .clear();
        Ok(())
    }

    pub fn snapshot(&self) -> std::io::Result<Vec<UiComponent>> {
        self.components
            .lock()
            .map_err(|_| std::io::Error::other("UI renderer is unavailable"))
            .map(|components| components.clone())
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ChatReply {
    pub text: String,
    pub ui: Vec<UiComponent>,
}

#[cfg(feature = "live-model")]
pub struct SupportChat {
    agent: Agent,
    renderer: Arc<UiRenderer>,
}

#[cfg(feature = "live-model")]
impl SupportChat {
    pub async fn new(
        session_id: Option<&str>,
        storage: Option<Arc<dyn Storage>>,
    ) -> strands::Result<Self> {
        let renderer = Arc::new(UiRenderer::default());
        let mut options = WorkshopAgentOptions::new(UI_SYSTEM_PROMPT).tools(tool_list![
            LookupOrder,
            CreateSupportCase,
            renderer.tools()
        ]);
        if let (Some(session_id), Some(storage)) = (session_id, storage) {
            options = options.session_manager(
                SessionManager::builder()
                    .session_id(session_id)
                    .storage(storage)
                    .build()?,
            );
        }
        let agent = create_workshop_agent(options).await?;

        Ok(Self { agent, renderer })
    }

    pub async fn send(&mut self, message: &str) -> strands::Result<ChatReply> {
        let normalized_action = parse_ui_action(message)
            .map_err(strands::Error::other)?
            .map(|action| format_ui_action(&action.name, &action.values))
            .transpose()
            .map_err(strands::Error::other)?;
        let message = normalized_action.as_deref().unwrap_or(message);
        self.renderer.clear()?;
        let result = self.agent.invoke(message).await?;
        Ok(ChatReply {
            text: result.to_string().trim().to_owned(),
            ui: self.renderer.snapshot()?,
        })
    }

    pub async fn shutdown(&mut self) -> strands::Result<()> {
        self.agent.shutdown().await
    }
}

#[cfg(feature = "live-model")]
#[derive(Debug, Deserialize)]
struct ChatRequest {
    chat: String,
    message: String,
}

#[cfg(feature = "live-model")]
#[derive(Debug, Deserialize)]
struct AgentCoreRequest {
    #[serde(default)]
    prompt: Option<String>,
    #[serde(default)]
    message: Option<String>,
    #[serde(default)]
    chat: Option<String>,
    #[serde(default, alias = "sessionId")]
    session_id: Option<String>,
}

#[cfg(feature = "live-model")]
impl AgentCoreRequest {
    fn into_chat_request(
        self,
        runtime_session_id: Option<&str>,
    ) -> Result<ChatRequest, &'static str> {
        let message = self
            .prompt
            .or(self.message)
            .ok_or("Expected a prompt or message field.")?;
        let chat = runtime_session_id
            .map(str::to_owned)
            .or(self.chat)
            .or(self.session_id)
            .unwrap_or_else(|| "agentcore-local-session".to_owned());
        Ok(ChatRequest { chat, message })
    }
}

#[cfg(feature = "live-model")]
#[derive(Clone)]
struct AppState {
    chats: Arc<AsyncMutex<HashMap<String, Arc<AsyncMutex<SupportChat>>>>>,
    storage: Option<Arc<dyn Storage>>,
    readiness: HealthReport,
}

#[cfg(feature = "live-model")]
impl AppState {
    fn new(storage: Option<Arc<dyn Storage>>, readiness: HealthReport) -> Self {
        Self {
            chats: Arc::new(AsyncMutex::new(HashMap::new())),
            storage,
            readiness,
        }
    }

    async fn chat(&self, id: &str) -> strands::Result<Arc<AsyncMutex<SupportChat>>> {
        let mut chats = self.chats.lock().await;
        if let Some(chat) = chats.get(id) {
            return Ok(chat.clone());
        }
        let chat = Arc::new(AsyncMutex::new(
            SupportChat::new(self.storage.as_ref().map(|_| id), self.storage.clone()).await?,
        ));
        chats.insert(id.to_owned(), chat.clone());
        Ok(chat)
    }
}

#[cfg(any(feature = "live-model", test))]
fn valid_chat_id(id: &str) -> bool {
    !id.is_empty()
        && id.len() <= 64
        && id
            .bytes()
            .all(|byte| byte.is_ascii_lowercase() || byte.is_ascii_digit() || byte == b'-')
}

#[cfg(any(feature = "live-model", test))]
fn valid_chat_message(message: &str) -> bool {
    !message.trim().is_empty() && message.chars().count() <= MAX_CHAT_MESSAGE_CHARS
}

#[cfg(feature = "live-model")]
async fn chat_endpoint(
    State(state): State<AppState>,
    Json(request): Json<ChatRequest>,
) -> Result<Json<ChatReply>, (StatusCode, Json<Value>)> {
    if !valid_chat_id(&request.chat) || !valid_chat_message(&request.message) {
        return Err(api_error(
            StatusCode::BAD_REQUEST,
            "Expected a message of 1 to 4,000 characters and a UUID-like chat id.",
        ));
    }
    send_validated_chat(state, request).await
}

#[cfg(feature = "live-model")]
async fn send_validated_chat(
    state: AppState,
    request: ChatRequest,
) -> Result<Json<ChatReply>, (StatusCode, Json<Value>)> {
    let chat = state
        .chat(&request.chat)
        .await
        .map_err(|error| internal_api_error("failed to initialize chat", &error))?;
    let mut chat = chat.lock().await;
    chat.send(&request.message)
        .await
        .map(Json)
        .map_err(|error| internal_api_error("chat turn failed", &error))
}

#[cfg(feature = "live-model")]
async fn agentcore_invocation_endpoint(
    headers: HeaderMap,
    State(state): State<AppState>,
    Json(request): Json<AgentCoreRequest>,
) -> Result<Json<ChatReply>, (StatusCode, Json<Value>)> {
    let runtime_session_id = headers
        .get("x-amzn-bedrock-agentcore-runtime-session-id")
        .map(|value| {
            value.to_str().map_err(|_| {
                api_error(
                    StatusCode::BAD_REQUEST,
                    "The AgentCore runtime session header must contain ASCII text.",
                )
            })
        })
        .transpose()?;
    let request = request
        .into_chat_request(runtime_session_id)
        .map_err(|message| api_error(StatusCode::BAD_REQUEST, message))?;
    if !valid_agentcore_session_id(&request.chat) || !valid_chat_message(&request.message) {
        return Err(api_error(
            StatusCode::BAD_REQUEST,
            "Expected a prompt of 1 to 4,000 characters and an AgentCore session id containing no more than 100 letters, digits, or hyphens.",
        ));
    }
    send_validated_chat(state, request).await
}

#[cfg(any(feature = "live-model", test))]
fn valid_agentcore_session_id(id: &str) -> bool {
    !id.is_empty()
        && id.len() <= 100
        && id
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || byte == b'-')
}

#[cfg(feature = "live-model")]
fn api_error(status: StatusCode, message: &str) -> (StatusCode, Json<Value>) {
    (status, Json(serde_json::json!({"error": message})))
}

#[cfg(feature = "live-model")]
fn internal_api_error(context: &str, error: &dyn fmt::Display) -> (StatusCode, Json<Value>) {
    eprintln!("{context}: {error}");
    api_error(
        StatusCode::INTERNAL_SERVER_ERROR,
        INTERNAL_API_ERROR_MESSAGE,
    )
}

#[cfg(feature = "live-model")]
async fn health_endpoint() -> Json<HealthReport> {
    Json(HealthReport::live())
}

#[cfg(feature = "live-model")]
async fn agentcore_ping_endpoint(State(state): State<AppState>) -> (StatusCode, Json<Value>) {
    let status = if state.readiness.is_ready() {
        StatusCode::OK
    } else {
        StatusCode::SERVICE_UNAVAILABLE
    };
    (
        status,
        Json(serde_json::json!({
            "status": if status == StatusCode::OK { "Healthy" } else { "Unhealthy" }
        })),
    )
}

#[cfg(feature = "live-model")]
async fn readiness_endpoint(State(state): State<AppState>) -> (StatusCode, Json<HealthReport>) {
    let status = if state.readiness.is_ready() {
        StatusCode::OK
    } else {
        StatusCode::SERVICE_UNAVAILABLE
    };
    (status, Json(state.readiness))
}

#[cfg(feature = "live-model")]
pub async fn serve_support_app(persist: bool) -> Result<(), Box<dyn std::error::Error>> {
    let config = RuntimeConfig::from_env()?;
    if persist {
        std::fs::create_dir_all(&config.session_dir)?;
    }
    let storage = persist.then(|| {
        let root = config.session_dir.clone();
        println!("Conversation snapshots are stored under {}", root.display());
        Arc::new(LocalFileStorage::new(root)) as Arc<dyn Storage>
    });
    let web_root = std::env::var_os("WEB_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("web"));
    let static_files =
        ServeDir::new(&web_root).fallback(ServeFile::new(web_root.join("index.html")));
    let readiness = HealthReport::ready(!config.model_id.is_empty(), true);
    let app = Router::new()
        .route("/api/chat", post(chat_endpoint))
        .route("/health", get(health_endpoint))
        .route("/ready", get(readiness_endpoint))
        .route("/ping", get(agentcore_ping_endpoint))
        .route("/invocations", post(agentcore_invocation_endpoint))
        .fallback_service(static_files)
        .with_state(AppState::new(storage, readiness));
    let address = config.address();
    let listener = tokio::net::TcpListener::bind(&address).await?;
    println!("Open http://{address}");
    axum::serve(listener, app)
        .with_graceful_shutdown(shutdown_signal())
        .await?;
    Ok(())
}

#[cfg(feature = "live-model")]
pub fn session_root() -> PathBuf {
    std::env::var_os("SESSION_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|| Path::new(env!("CARGO_MANIFEST_DIR")).join(".workshop-sessions"))
}

#[cfg(feature = "live-model")]
async fn shutdown_signal() {
    let _ = tokio::signal::ctrl_c().await;
}

#[cfg(feature = "live-model")]
impl IntoResponse for UiActionError {
    fn into_response(self) -> axum::response::Response {
        api_error(StatusCode::BAD_REQUEST, &self.to_string()).into_response()
    }
}

#[cfg(test)]
mod tests {
    use super::{valid_chat_id, valid_chat_message};

    #[test]
    fn chat_message_validation_enforces_the_shared_limit() {
        assert!(!valid_chat_message(""));
        assert!(!valid_chat_message(" \n"));
        assert!(valid_chat_message("hello"));
        assert!(valid_chat_message(&"a".repeat(4_000)));
        assert!(!valid_chat_message(&"a".repeat(4_001)));
    }

    #[test]
    fn chat_ids_match_the_persistent_session_contract() {
        assert!(valid_chat_id("123e4567-e89b-12d3-a456-426614174000"));
        assert!(!valid_chat_id("ABC"));
        assert!(!valid_chat_id("chat_id"));
    }

    #[cfg(feature = "live-model")]
    #[test]
    fn agentcore_requests_accept_prompt_or_message() {
        use super::AgentCoreRequest;

        let prompt = AgentCoreRequest {
            prompt: Some("Where is ORD-123?".to_owned()),
            message: None,
            chat: Some("agentcore-check".to_owned()),
            session_id: None,
        }
        .into_chat_request(Some("runtime-session-00000000000000000000000000000001"))
        .unwrap();
        assert_eq!(
            prompt.chat,
            "runtime-session-00000000000000000000000000000001"
        );
        assert_eq!(prompt.message, "Where is ORD-123?");

        let message = AgentCoreRequest {
            prompt: None,
            message: Some("Help Riley".to_owned()),
            chat: None,
            session_id: Some("agentcore-session-2".to_owned()),
        }
        .into_chat_request(None)
        .unwrap();
        assert_eq!(message.chat, "agentcore-session-2");
        assert_eq!(message.message, "Help Riley");

        let camel_case: AgentCoreRequest = serde_json::from_value(serde_json::json!({
            "prompt": "Use the direct invocation session.",
            "sessionId": "agentcore-session-3"
        }))
        .unwrap();
        assert_eq!(
            camel_case.into_chat_request(None).unwrap().chat,
            "agentcore-session-3"
        );
    }

    #[test]
    fn agentcore_session_ids_accept_the_runtime_contract_shape() {
        use super::valid_agentcore_session_id;

        assert!(valid_agentcore_session_id(
            "project-XYZ-00000000000000000000000000000001"
        ));
        assert!(!valid_agentcore_session_id("session/with/a/path"));
        assert!(!valid_agentcore_session_id(&"x".repeat(101)));
    }

    #[cfg(feature = "live-model")]
    #[test]
    fn internal_errors_do_not_expose_provider_details() {
        use axum::http::StatusCode;

        use super::{INTERNAL_API_ERROR_MESSAGE, internal_api_error};

        let provider_error = "sentinel-provider-secret";
        let (status, body) = internal_api_error("test failure", &provider_error);
        let payload = body.0.to_string();

        assert_eq!(status, StatusCode::INTERNAL_SERVER_ERROR);
        assert_eq!(body.0["error"], INTERNAL_API_ERROR_MESSAGE);
        assert!(!payload.contains(provider_error));
    }
}
