from pydantic import BaseModel, Field


class BlockchainStatus(BaseModel):
    network: str = Field(..., examples=["mainnet"])
    synced: bool = True
    latest_block: int = Field(..., ge=0)


class BlockchainTransactionRequest(BaseModel):
    to_address: str = Field(..., min_length=1, max_length=128)
    amount: str = Field(..., description="Decimal string amount")
