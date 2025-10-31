from datetime import datetime, timezone
from typing import Optional

from pytoniq import LiteClient, LiteBalancer
from pytoniq_core import BlockIdExt

from indexer.chains.base import ChainInterface, Block


class TONChainClient(ChainInterface):
    """TON blockchain client using pytoniq"""
    
    def __init__(
        self,
        network: str = "mainnet",
        liteserver_index: int = 0,
        trust_level: int = 2,
        timeout: int = 15,
        use_balancer: bool = True
    ):
        self.network = network
        self.liteserver_index = liteserver_index
        self.trust_level = trust_level
        self.timeout = timeout
        self.use_balancer = use_balancer
        self._client: Optional[LiteClient | LiteBalancer] = None
        self._connected = False
    
    async def connect(self) -> None:
        """Connect to TON LiteServer"""
        if self.use_balancer:
            self._client = LiteBalancer.from_mainnet_config(
                trust_level=self.trust_level
            ) if self.network == "mainnet" else LiteBalancer.from_testnet_config(
                trust_level=self.trust_level
            )
        else:
            self._client = LiteClient.from_mainnet_config(
                ls_i=self.liteserver_index,
                trust_level=self.trust_level,
                timeout=self.timeout
            ) if self.network == "mainnet" else LiteClient.from_testnet_config(
                ls_i=self.liteserver_index,
                trust_level=self.trust_level,
                timeout=self.timeout
            )
        
        if self.use_balancer:
            await self._client.start_up()
        else:
            await self._client.connect()
        
        self._connected = True
    
    async def disconnect(self) -> None:
        """Disconnect from TON LiteServer"""
        if self._client:
            if self.use_balancer:
                await self._client.close_all()
            else:
                await self._client.close()
            self._connected = False
    
    async def is_connected(self) -> bool:
        """Check if connected to TON network"""
        return self._connected and self._client is not None
    
    async def get_latest_block_number(self) -> int:
        """Get latest masterchain block seqno"""
        if not await self.is_connected():
            await self.connect()
        
        masterchain_info = await self._client.get_masterchain_info()
        return masterchain_info.last.seqno
    
    async def get_block_by_seqno(self, seqno: int, workchain: int = 0) -> Block:
        """
        Get block by sequence number.
        
        :param seqno: Sequence number
        :param workchain: Workchain ID (0 for basechain, -1 for masterchain)
        :return: Block object
        """
        if not await self.is_connected():
            await self.connect()
        
        block_id, _ = await self._client.lookup_block(
            workchain=workchain,
            shard=workchain * 2**63,
            seqno=seqno,
            lt=None,
            unixtime=None
        )
        
        return await self._block_id_to_block(block_id)
    
    async def get_block(self, block_number: int) -> Block:
        """Get block by block number (alias for get_block_by_seqno)"""
        return await self.get_block_by_seqno(block_number, workchain=0)
    
    async def _block_id_to_block(self, block_id: BlockIdExt) -> Block:
        """Convert BlockIdExt to unified Block object"""
        timestamp = datetime.fromtimestamp(block_id.gen_utime, tz=timezone.utc)
        
        prev_hash = ""
        if hasattr(block_id, 'prev_refs') and block_id.prev_refs:
            prev_ref = block_id.prev_refs[0]
            if hasattr(prev_ref, 'root_hash'):
                prev_hash = prev_ref.root_hash.hex()
        
        block_hash = block_id.root_hash.hex() if hasattr(block_id, 'root_hash') else ""
        
        return Block(
            block_number=block_id.seqno,
            block_hash=block_hash,
            parent_hash=prev_hash,
            timestamp=timestamp,
            raw_data=block_id
        )
    
    def get_parent_hash(self, block: Block) -> str:
        """Extract parent hash from TON block"""
        if block.raw_data and hasattr(block.raw_data, 'prev_refs'):
            if block.raw_data.prev_refs:
                prev_ref = block.raw_data.prev_refs[0]
                if hasattr(prev_ref, 'root_hash'):
                    return prev_ref.root_hash.hex()
        return block.parent_hash or ""
    
    def get_block_timestamp(self, block: Block) -> datetime:
        """Get block timestamp"""
        return block.timestamp
    
    def get_events_from_block(self, block: Block) -> list:
        """This method is implemented in TONEventParser"""
        raise NotImplementedError("Use TONEventParser to extract events from blocks")
