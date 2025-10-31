from typing import List

from indexer.chains.base import Block, Event
from indexer.chains.ton.client import TONChainClient
from indexer.chains.ton.parser import TONEventParser
from indexer.models.event import BlockchainEvent


class EventParser:
    """Universal event parser that delegates to chain-specific parsers"""
    
    def __init__(self, chain_client):
        self.chain_client = chain_client
        self.chain_type = self._detect_chain_type(chain_client)
        
        if self.chain_type == "ton":
            self.parser = TONEventParser(chain_client)
        else:
            self.parser = None
    
    def _detect_chain_type(self, chain_client) -> str:
        """Detect chain type from client"""
        class_name = chain_client.__class__.__name__.lower()
        if "ton" in class_name:
            return "ton"
        elif "ethereum" in class_name or "eth" in class_name:
            return "eth"
        elif "solana" in class_name or "sol" in class_name:
            return "sol"
        return "unknown"
    
    async def parse_block_to_events(self, block: Block, chain: str) -> List[Event]:
        """
        Parse a block into events using chain-specific parser.
        
        :param block: Block object
        :param chain: Chain identifier
        :return: List of Event objects
        """
        if self.chain_type == "ton" and self.parser:
            return await self.parser.get_events_from_block(block)
        
        return []
    
    def events_to_db_models(
        self,
        events: List[Event],
        chain: str
    ) -> List[BlockchainEvent]:
        """
        Convert Event objects to BlockchainEvent database models.
        
        :param events: List of Event objects
        :param chain: Chain identifier
        :return: List of BlockchainEvent models
        """
        db_events = []
        
        for event in events:
            db_event = BlockchainEvent(
                chain=chain,
                block_number=event.block_number,
                tx_hash=event.tx_hash,
                event_type=event.event_type,
                payload=event.payload,
                ts=event.timestamp
            )
            db_events.append(db_event)
        
        return db_events
    
    async def parse_and_normalize(
        self,
        block: Block,
        chain: str
    ) -> List[BlockchainEvent]:
        """
        Parse block to events and normalize to database models.
        
        :param block: Block object
        :param chain: Chain identifier
        :return: List of BlockchainEvent models
        """
        events = await self.parse_block_to_events(block, chain)
        return self.events_to_db_models(events, chain)
