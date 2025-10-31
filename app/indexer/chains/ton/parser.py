from datetime import datetime
from typing import List

from pytoniq_core import Transaction, Message

from indexer.chains.base import Block, Event
from indexer.chains.ton.client import TONChainClient


class TONEventParser:
    """Parser for TON-specific events"""
    
    def __init__(self, client: TONChainClient):
        self.client = client
    
    async def extract_transactions(self, block: Block) -> List[Transaction]:
        """
        Extract transactions from a TON block.
        
        :param block: Block object with TON BlockIdExt in raw_data
        :return: List of Transaction objects
        """
        if not block.raw_data:
            return []
        
        try:
            transactions = await self.client._client.raw_get_block_transactions_ext(
                block=block.raw_data
            )
            return transactions or []
        except Exception:
            return []
    
    def parse_transaction_to_events(self, transaction: Transaction, block: Block) -> List[Event]:
        """
        Parse a TON transaction into events.
        
        :param transaction: TON Transaction object
        :param block: Block object
        :return: List of Event objects
        """
        events = []
        
        tx_hash = transaction.hash().hex() if hasattr(transaction, 'hash') else ""
        
        in_msg = transaction.in_msg if hasattr(transaction, 'in_msg') else None
        if in_msg:
            event = self._parse_message(in_msg, tx_hash, block, "in_message")
            if event:
                events.append(event)
        
        out_msgs = getattr(transaction, 'out_msgs', []) or []
        for idx, out_msg in enumerate(out_msgs):
            event = self._parse_message(out_msg, tx_hash, block, f"out_message_{idx}")
            if event:
                events.append(event)
        
        if not events:
            events.append(Event(
                tx_hash=tx_hash,
                event_type="transaction",
                payload={
                    "transaction_type": "internal" if in_msg else "external",
                    "lt": getattr(transaction, 'lt', None),
                    "account": transaction.account_addr.hex() if hasattr(transaction, 'account_addr') else None
                },
                block_number=block.block_number,
                timestamp=block.timestamp
            ))
        
        return events
    
    def _parse_message(self, message: Message, tx_hash: str, block: Block, event_type_prefix: str) -> Event | None:
        """
        Parse a TON message into an event.
        
        :param message: TON Message object
        :param tx_hash: Transaction hash
        :param block: Block object
        :param event_type_prefix: Prefix for event type
        :return: Event object or None
        """
        if not message:
            return None
        
        msg_type = "internal" if hasattr(message, 'src') and message.src else "external"
        
        payload = {
            "message_type": msg_type,
            "source": message.src.addr.hex() if hasattr(message, 'src') and message.src else None,
            "destination": message.dst.addr.hex() if hasattr(message, 'dst') and message.dst else None,
            "value": str(message.value.coins) if hasattr(message, 'value') and message.value else "0",
            "body": message.body.hex() if hasattr(message, 'body') and message.body else None,
            "created_lt": message.created_lt if hasattr(message, 'created_lt') else None,
        }
        
        return Event(
            tx_hash=tx_hash,
            event_type=f"{event_type_prefix}_{msg_type}",
            payload=payload,
            block_number=block.block_number,
            timestamp=block.timestamp
        )
    
    async def get_events_from_block(self, block: Block) -> List[Event]:
        """
        Extract all events from a TON block.
        
        :param block: Block object
        :return: List of Event objects
        """
        events = []
        
        if block.raw_data and block.raw_data.workchain != -1:
            transactions = await self.extract_transactions(block)
            
            for transaction in transactions:
                tx_events = self.parse_transaction_to_events(transaction, block)
                events.extend(tx_events)
        
        return events
