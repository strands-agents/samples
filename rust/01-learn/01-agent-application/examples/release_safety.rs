use strands_rust_agent_application::production::{
    ReleaseDecision, ReleaseEvidence, evaluate_release,
};

fn env_flag(name: &str) -> bool {
    std::env::var(name).map_or(true, |value| value == "true")
}

fn positive_number(name: &str, default: u64) -> u64 {
    std::env::var(name)
        .ok()
        .and_then(|value| value.parse::<u64>().ok())
        .filter(|value| *value > 0)
        .unwrap_or(default)
}

fn main() {
    let evidence = ReleaseEvidence {
        image_digest: std::env::var("IMAGE_DIGEST")
            .unwrap_or_else(|_| format!("sha256:{}", "1".repeat(64))),
        previous_image: std::env::var("PREVIOUS_IMAGE")
            .unwrap_or_else(|_| "support-agent:previous".to_owned()),
        tests_passed: env_flag("TESTS_PASSED"),
        smoke_passed: env_flag("SMOKE_PASSED"),
    };
    let cleanup_after_hours = positive_number("CLEANUP_AFTER_HOURS", 24);
    let log_retention_days = positive_number("LOG_RETENTION_DAYS", 30);

    match evaluate_release(&evidence) {
        ReleaseDecision::Promote {
            image_digest,
            rollback_image,
        } => {
            println!("promote {image_digest}");
            println!("rollback target: {rollback_image}");
            println!("rollback plan: redeploy the target above if health or chat checks regress");
            println!(
                "cleanup plan: keep candidate and rollback artifacts for at least {cleanup_after_hours} hours"
            );
            println!(
                "log retention: keep deployment, smoke-test, and agent logs for {log_retention_days} days"
            );
        }
        ReleaseDecision::Hold { reasons } => {
            println!("hold release:");
            for reason in reasons {
                println!("- {reason}");
            }
            println!(
                "cleanup plan: preserve the candidate and rollback artifacts for investigation"
            );
            println!(
                "log retention: keep deployment, smoke-test, and agent logs for {log_retention_days} days"
            );
            std::process::exit(1);
        }
    }
}
