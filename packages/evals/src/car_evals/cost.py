from dataclasses import dataclass

from car_agent import SearchResult

TOKENS_PER_PRICE_UNIT = 1_000_000
CACHE_WRITE_FACTOR = 1.25


@dataclass(frozen=True, slots=True)
class Price:
    input_usd: float
    output_usd: float
    cache_read_usd: float

    def cost_usd(self, result: SearchResult) -> float:
        uncached = result.input_tokens - result.cache_read_tokens - result.cache_write_tokens
        usd = (
            uncached * self.input_usd
            + result.cache_read_tokens * self.cache_read_usd
            + result.cache_write_tokens * CACHE_WRITE_FACTOR * self.input_usd
            + result.output_tokens * self.output_usd
        )
        return usd / TOKENS_PER_PRICE_UNIT


PRICES = {
    "claude-haiku-4-5": Price(input_usd=1.00, output_usd=5.00, cache_read_usd=0.10),
    "claude-haiku-5-5": Price(input_usd=0.10, output_usd=0.50, cache_read_usd=0.01),
    "claude-sonnet-5-5": Price(input_usd=2.00, output_usd=10.00, cache_read_usd=0.10),
}


def price_of(model_id: str) -> Price:
    for name, price in PRICES.items():
        if name in model_id:
            return price
    msg = (
        f"No price is known for the model {model_id!r}. The id must contain one of: "
        f"{', '.join(PRICES)}. Add the price to PRICES in car_evals/cost.py."
    )
    raise ValueError(msg)
