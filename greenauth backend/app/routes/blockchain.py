from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.blockchain.service import BlockchainService
from app.dependencies import CurrentUser, get_db
from app.schemas.blockchain import BlockchainStatus, BlockchainTransactionRequest

router = APIRouter()


@router.get("/status", response_model=BlockchainStatus)
async def blockchain_status(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> BlockchainStatus:
    _ = current_user, db
    return await BlockchainService().get_status()


@router.post("/submit", response_model=dict)
async def submit_transaction(
    body: BlockchainTransactionRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> dict:
    _ = current_user, db
    return await BlockchainService().submit_transaction(body)
