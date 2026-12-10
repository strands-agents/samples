use strands_rust_agent_application::{
    ORDER_ID, checkpoint_summary, lookup_order, normalize_order_id,
};

#[tokio::main]
async fn main() {
    assert_eq!(normalize_order_id("ord 123"), ORDER_ID);
    assert_eq!(
        lookup_order(ORDER_ID.to_owned())
            .await
            .expect("the workshop order should exist")
            .status,
        "in transit"
    );
    assert_eq!(
        checkpoint_summary(ORDER_ID)
            .await
            .expect("the workshop checkpoint should use known order data"),
        "ORD-123 is in transit and is expected Friday."
    );
    println!("All deterministic Build a Support Agent, End to End checks passed.");
}
