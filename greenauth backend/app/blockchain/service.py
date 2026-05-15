from app.schemas.blockchain import BlockchainStatus, BlockchainTransactionRequest


class BlockchainService:
    async def get_status(self) -> BlockchainStatus:
        return BlockchainStatus(network="mainnet", synced=True, latest_block=0)

    async def submit_transaction(self, body: BlockchainTransactionRequest) -> dict:
        return {"accepted": True, "to_address": body.to_address, "amount": body.amount}
