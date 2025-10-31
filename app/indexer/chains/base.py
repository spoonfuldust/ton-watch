from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Any, Dict


class Block:
    """Unified block representation"""
    def __init__(
        self,
        block_number: int,
        block_hash: str,
        parent_hash: str,
        timestamp: datetime,
        raw_data: Any = None
    ):
        self.block_number = block_number
        self.block_hash = block_hash
        self.parent_hash = parent_hash
        self.timestamp = timestamp
        self.raw_data = raw_data


class Event:
    """Unified event representation"""
    def __init__(
        self,
        tx_hash: str,
        event_type: str,
        payload: Dict,
        block_number: int,
        timestamp: datetime
    ):
        self.tx_hash = tx_hash
        self.event_type = event_type
        self.payload = payload
        self.block_number = block_number
        self.timestamp = timestamp


class ChainInterface(ABC):
    """Abstract interface for blockchain interactions"""
    
    @abstractmethod
    async def get_block(self, block_number: int) -> Block:
        """
        Get block by block number/seqno.
        
        :param block_number: Block number or sequence number
        :return: Block object
        """
        raise NotImplementedError
    
    @abstractmethod
    async def get_latest_block_number(self) -> int:
        """
        Get the latest block number/seqno.
        
        :return: Latest block number
        """
        raise NotImplementedError
    
    @abstractmethod
    async def get_block_by_seqno(self, seqno: int, workchain: int = 0) -> Block:
        """
        Get block by sequence number (for TON).
        
        :param seqno: Sequence number
        :param workchain: Workchain ID (0 for basechain, -1 for masterchain)
        :return: Block object
        """
        raise NotImplementedError
    
    @abstractmethod
    def get_events_from_block(self, block: Block) -> List[Event]:
        """
        Extract events from a block.
        
        :param block: Block object
        :return: List of Event objects
        """
        raise NotImplementedError
    
    @abstractmethod
    def get_parent_hash(self, block: Block) -> str:
        """
        Get parent hash from block.
        
        :param block: Block object
        :return: Parent block hash
        """
        raise NotImplementedError
    
    @abstractmethod
    def get_block_timestamp(self, block: Block) -> datetime:
        """
        Get block timestamp.
        
        :param block: Block object
        :return: Block timestamp
        """
        raise NotImplementedError
    
    @abstractmethod
    async def connect(self) -> None:
        """Connect to blockchain network"""
        raise NotImplementedError
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from blockchain network"""
        raise NotImplementedError
    
    @abstractmethod
    async def is_connected(self) -> bool:
        """Check if connected to network"""
        raise NotImplementedError
