"""Frozen reference rule, independent of the LLM service and its model metadata."""


def reference_action(prediction, snapshot, portfolio):
    target_long = (
        prediction.predicted_return > 0.0005 and snapshot.close > snapshot.sma20
    )
    if target_long:
        return "HOLD_POSITION" if portfolio.quantity_btc > 0 else "BUY"
    return "SELL" if portfolio.quantity_btc > 0 else "HOLD_CASH"
