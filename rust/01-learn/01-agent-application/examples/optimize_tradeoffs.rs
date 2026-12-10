use strands::testing::{MockModel, MockTurn};
use strands::{Agent, Usage};
use strands_rust_agent_application::production::{
    ModelProfile, ProfileCriteria, choose_qualified_profile, evaluate_profile,
};

#[tokio::main]
async fn main() -> strands::Result<()> {
    let profiles = [
        ModelProfile {
            name: "fast",
            quality: 7,
            latency_ms: 350,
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
    let model = MockModel::new().with_turn(
        MockTurn::text("The support response is complete.")
            .with_usage(Usage::new(1_200, 180, 1_380)),
    );
    let mut agent = Agent::builder().model(model).printer(false).build()?;
    let result = agent.invoke("Draft the support response.").await?;
    let usage = result
        .metrics()
        .expect("the agent records metrics")
        .accumulated_usage;
    let criteria = ProfileCriteria {
        minimum_quality: 8,
        maximum_latency_ms: 750,
        maximum_estimated_cost: 0.007,
    };

    println!(
        "mock SDK usage: input_tokens={} output_tokens={}",
        usage.input_tokens, usage.output_tokens
    );
    println!(
        "benchmark criteria: quality>={} latency<={}ms estimated_cost<=${:.3}",
        criteria.minimum_quality, criteria.maximum_latency_ms, criteria.maximum_estimated_cost
    );
    for profile in &profiles {
        let evaluation =
            evaluate_profile(profile, criteria, usage.input_tokens, usage.output_tokens);
        println!(
            "fixture={} quality={} latency_ms={} estimated_cost=${:.6} qualifies={}",
            profile.name,
            profile.quality,
            profile.latency_ms,
            evaluation.estimated_cost,
            evaluation.qualifies()
        );
    }
    let selected =
        choose_qualified_profile(&profiles, criteria, usage.input_tokens, usage.output_tokens)
            .expect("at least one benchmark profile meets every criterion");
    println!("selected profile: {}", selected.name);
    println!("Quality, latency, and price fixtures in this lesson are illustrative.");
    println!(
        "Replace them with measured evaluation, latency, and provider pricing data before changing production routing."
    );

    agent.shutdown().await
}
