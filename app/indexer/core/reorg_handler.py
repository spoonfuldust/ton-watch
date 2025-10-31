from typing import Optional, Deque
from collections import deque

from indexer.chains.base import Block
from indexer.core.storage import StorageLayer
from indexer.chains.ton.client import TONChainClient


class ReorgHandler:
    """Handler for blockchain reorganizations (reorgs)"""
    
    def __init__(
        self,
        storage: StorageLayer,
        chain_client,
        max_reorg_depth: int = 2
    ):
        self.storage = storage
        self.chain_client = chain_client
        self.max_reorg_depth = max_reorg_depth
        self._block_history: Deque[Block] = deque(maxlen=max_reorg_depth + 1)
    
    async def check_and_handle_reorg(
        self,
        new_block: Block,
        chain: str
    ) -> tuple[bool, Optional[list[Block]]]:
        """
        Check if a reorg occurred and handle it.
        
        :param new_block: Newly fetched block
        :param chain: Chain identifier
        :return: Tuple of (reorg_detected, blocks_to_reindex)
        """
        if len(self._block_history) == 0:
            self._block_history.append(new_block)
            return False, None
        
        last_block = self._block_history[-1]
        
        expected_parent_hash = last_block.block_hash
        actual_parent_hash = self.chain_client.get_parent_hash(new_block)
        
        if actual_parent_hash != expected_parent_hash:
            reorg_depth = await self._detect_reorg_depth(
                new_block,
                chain
            )
            
            if reorg_depth > 0 and reorg_depth <= self.max_reorg_depth:
                blocks_to_reindex = await self._rollback_and_get_reindex_blocks(
                    reorg_depth,
                    chain
                )
                
                self._block_history.clear()
                self._block_history.append(new_block)
                
                return True, blocks_to_reindex
        
        self._block_history.append(new_block)
        return False, None
    
    async def _detect_reorg_depth(
        self,
        new_block: Block,
        chain: str
    ) -> int:
        """
        Detect the depth of reorg by checking parent hashes.
        
        :param new_block: New block that doesn't match
        :param chain: Chain identifier
        :return: Reorg depth (0 if no reorg detected)
        """
        if len(self._block_history) == 0:
            return 0
        
        for depth in range(1, min(len(self._block_history), self.max_reorg_depth) + 1):
            check_block = self._block_history[-depth]
            parent_hash = self.chain_client.get_parent_hash(new_block)
            
            if parent_hash == check_block.block_hash:
                return depth - 1
        
        return self.max_reorg_depth
    
    async def _rollback_and_get_reindex_blocks(
        self,
        reorg_depth: int,
        chain: str
    ) -> list[Block]:
        """
        Rollback blocks and return list of blocks to reindex.
        
        :param reorg_depth: Depth of reorg
        :param chain: Chain identifier
        :return: List of blocks to reindex
        """
        blocks_to_reindex = []
        
        if len(self._block_history) < reorg_depth:
            reorg_depth = len(self._block_history)
        
        rollback_blocks = list(self._block_history)[-reorg_depth:]
        
        if rollback_blocks:
            min_block = min(b.block_number for b in rollback_blocks)
            max_block = max(b.block_number for b in rollback_blocks)
            
            deleted = await self.storage.delete_events_by_block_range(
                chain=chain,
                from_block=min_block,
                to_block=max_block
            )
        
        for block in rollback_blocks:
            blocks_to_reindex.append(block)
        
        self._block_history = deque(
            list(self._block_history)[:-reorg_depth],
            maxlen=self.max_reorg_depth + 1
        )
        
        return blocks_to_reindex
    
    def add_block_to_history(self, block: Block) -> None:
        """Add a processed block to history"""
        self._block_history.append(block)
    
    def clear_history(self) -> None:
        """Clear block history"""
        self._block_history.clear()
