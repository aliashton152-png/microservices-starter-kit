"""Kafka event consumer base class for microservices."""
import json
import logging
import asyncio
from typing import Callable, List, Optional, Dict, Any
from kafka import KafkaConsumer
from kafka.errors import KafkaError as KafkaErrorBase
from .models import BaseEvent, EventTopic, deserialize_event, EventType
from ..utils.exceptions import KafkaError

logger = logging.getLogger(__name__)


class EventConsumer:
    """Base class for consuming events from Kafka topics."""

    def __init__(
        self,
        bootstrap_servers: str,
        group_id: str,
        topics: List[EventTopic],
        auto_offset_reset: str = "earliest",
    ):
        """
        Initialize Kafka consumer.

        Args:
            bootstrap_servers: Kafka bootstrap servers
            group_id: Consumer group ID
            topics: List of topics to subscribe to
            auto_offset_reset: Offset reset strategy
        """
        self.bootstrap_servers = bootstrap_servers.split(",") if "," in bootstrap_servers else [bootstrap_servers]
        self.group_id = group_id
        self.topics = [topic.value for topic in topics]
        self.auto_offset_reset = auto_offset_reset
        self.consumer: Optional[KafkaConsumer] = None
        self.running = False

        # Handler registry
        self.event_handlers: Dict[EventType, List[Callable]] = {}

    def register_handler(
        self,
        event_type: EventType,
        handler: Callable,
    ) -> None:
        """
        Register a handler for specific event type.

        Args:
            event_type: Type of event to handle
            handler: Async function to handle event
        """
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)
        logger.info(f"Registered handler for event type: {event_type}")

    def connect(self) -> None:
        """Connect to Kafka broker."""
        try:
            self.consumer = KafkaConsumer(
                *self.topics,
                bootstrap_servers=self.bootstrap_servers,
                group_id=self.group_id,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                auto_offset_reset=self.auto_offset_reset,
                enable_auto_commit=False,  # Manual commit for reliability
                session_timeout_ms=30000,
                heartbeat_interval_ms=10000,
                max_poll_interval_ms=300000,
            )
            logger.info(f"Connected to Kafka, subscribed to topics: {self.topics}")
        except Exception as e:
            logger.error(f"Failed to connect to Kafka: {str(e)}")
            raise KafkaError(f"Failed to connect to Kafka: {str(e)}")

    def close(self) -> None:
        """Close Kafka connection."""
        if self.consumer:
            self.consumer.close()
            logger.info("Disconnected from Kafka")

    async def start(self) -> None:
        """Start consuming events."""
        if not self.consumer:
            raise KafkaError("Consumer not connected. Call connect() first.")

        self.running = True
        logger.info("Starting event consumer")

        try:
            while self.running:
                # Poll for messages
                messages = self.consumer.poll(timeout_ms=1000)

                for topic_partition, records in messages.items():
                    for record in records:
                        await self._handle_message(record)

                # Periodic commit
                self.consumer.commit()

        except KeyboardInterrupt:
            logger.info("Consumer interrupted")
        except Exception as e:
            logger.error(f"Error in consumer loop: {str(e)}")
            raise KafkaError(f"Consumer error: {str(e)}")
        finally:
            self.close()

    async def _handle_message(self, message) -> None:
        """
        Handle incoming Kafka message.

        Args:
            message: Kafka message
        """
        try:
            # Deserialize event
            event_dict = message.value
            event = deserialize_event(event_dict)

            logger.info(
                f"Received event: type={event.event_type}, "
                f"id={event.event_id}, "
                f"aggregate_id={event.aggregate_id}"
            )

            # Process with idempotency check
            if await self._is_duplicate(event.event_id):
                logger.warning(f"Duplicate event received: {event.event_id}")
                return

            # Call registered handlers
            await self._call_handlers(event)

        except Exception as e:
            logger.error(f"Error handling message: {str(e)}", exc_info=True)

    async def _is_duplicate(self, event_id: str) -> bool:
        """
        Check if event was already processed.
        Override in subclass to implement actual deduplication.

        Args:
            event_id: Event ID to check

        Returns:
            True if duplicate, False otherwise
        """
        return False

    async def _call_handlers(self, event: BaseEvent) -> None:
        """
        Call registered handlers for event type.

        Args:
            event: Event to handle
        """
        handlers = self.event_handlers.get(event.event_type, [])

        if not handlers:
            logger.warning(f"No handlers registered for event type: {event.event_type}")
            return

        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception as e:
                logger.error(f"Error in event handler: {str(e)}", exc_info=True)

    def stop(self) -> None:
        """Stop consuming events."""
        self.running = False
        logger.info("Stopping event consumer")


class SyncEventConsumer:
    """Synchronous event consumer for background workers."""

    def __init__(
        self,
        bootstrap_servers: str,
        group_id: str,
        topics: List[EventTopic],
        auto_offset_reset: str = "earliest",
    ):
        """Initialize synchronous consumer."""
        self.bootstrap_servers = bootstrap_servers.split(",") if "," in bootstrap_servers else [bootstrap_servers]
        self.group_id = group_id
        self.topics = [topic.value for topic in topics]
        self.auto_offset_reset = auto_offset_reset
        self.consumer: Optional[KafkaConsumer] = None
        self.event_handlers: Dict[EventType, List[Callable]] = {}

    def register_handler(self, event_type: EventType, handler: Callable) -> None:
        """Register handler for event type."""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)

    def connect(self) -> None:
        """Connect to Kafka."""
        try:
            self.consumer = KafkaConsumer(
                *self.topics,
                bootstrap_servers=self.bootstrap_servers,
                group_id=self.group_id,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                auto_offset_reset=self.auto_offset_reset,
                enable_auto_commit=False,
            )
            logger.info(f"Connected to Kafka: {self.topics}")
        except Exception as e:
            logger.error(f"Failed to connect to Kafka: {str(e)}")
            raise KafkaError(f"Failed to connect: {str(e)}")

    def consume(self) -> None:
        """Start consuming events synchronously."""
        if not self.consumer:
            raise KafkaError("Consumer not connected")

        logger.info("Starting synchronous event consumer")

        try:
            for message in self.consumer:
                try:
                    event_dict = message.value
                    event = deserialize_event(event_dict)

                    handlers = self.event_handlers.get(event.event_type, [])
                    for handler in handlers:
                        handler(event)

                    self.consumer.commit()
                except Exception as e:
                    logger.error(f"Error processing message: {str(e)}")
        except KeyboardInterrupt:
            logger.info("Consumer interrupted")
        finally:
            self.consumer.close()

    def close(self) -> None:
        """Close consumer."""
        if self.consumer:
            self.consumer.close()
