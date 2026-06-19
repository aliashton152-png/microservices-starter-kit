"""Kafka event publisher for microservices."""
import json
import logging
from typing import Optional
from kafka import KafkaProducer
from kafka.errors import KafkaError as KafkaErrorBase
from .models import BaseEvent, EventTopic, get_topic_for_event
from ..utils.exceptions import KafkaError

logger = logging.getLogger(__name__)


class EventPublisher:
    """Publishes events to Kafka topics."""

    def __init__(self, bootstrap_servers: str):
        """Initialize Kafka producer."""
        self.bootstrap_servers = bootstrap_servers.split(",") if "," in bootstrap_servers else [bootstrap_servers]
        self.producer: Optional[KafkaProducer] = None

    def connect(self) -> None:
        """Connect to Kafka broker."""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                acks="all",  # Wait for all replicas
                retries=3,
                max_in_flight_requests_per_connection=1,  # Ensure ordering
            )
            logger.info("Connected to Kafka broker")
        except Exception as e:
            logger.error(f"Failed to connect to Kafka: {str(e)}")
            raise KafkaError(f"Failed to connect to Kafka: {str(e)}")

    def close(self) -> None:
        """Close Kafka connection."""
        if self.producer:
            self.producer.close()
            logger.info("Disconnected from Kafka broker")

    async def publish_event(
        self,
        event: BaseEvent,
        topic: Optional[EventTopic] = None,
    ) -> str:
        """
        Publish event to Kafka topic.

        Args:
            event: Event to publish
            topic: Optional topic override

        Returns:
            Event ID for tracking

        Raises:
            KafkaError: If publish fails
        """
        if not self.producer:
            raise KafkaError("Publisher not connected. Call connect() first.")

        # Determine topic
        target_topic = topic or get_topic_for_event(event.event_type)

        # Prepare payload
        payload = event.model_dump(mode="json")

        try:
            # Send event
            future = self.producer.send(
                target_topic.value,
                value=payload,
                key=event.aggregate_id.encode("utf-8"),  # Partition by aggregate_id for ordering
            )

            # Wait for send to complete
            record_metadata = future.get(timeout=10)

            logger.info(
                f"Event published: type={event.event_type}, "
                f"topic={record_metadata.topic}, "
                f"partition={record_metadata.partition}, "
                f"offset={record_metadata.offset}"
            )

            return event.event_id

        except KafkaErrorBase as e:
            logger.error(f"Failed to publish event {event.event_id}: {str(e)}")
            raise KafkaError(f"Failed to publish event: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error publishing event: {str(e)}")
            raise KafkaError(f"Unexpected error: {str(e)}")


class PublisherPool:
    """Manages a pool of Kafka publishers for async publishing."""

    def __init__(self, bootstrap_servers: str, pool_size: int = 1):
        """Initialize publisher pool."""
        self.bootstrap_servers = bootstrap_servers
        self.pool_size = pool_size
        self.publishers = [EventPublisher(bootstrap_servers) for _ in range(pool_size)]
        self.current_index = 0

    def connect_all(self) -> None:
        """Connect all publishers."""
        for publisher in self.publishers:
            publisher.connect()

    def close_all(self) -> None:
        """Close all publishers."""
        for publisher in self.publishers:
            publisher.close()

    async def publish_event(
        self,
        event: BaseEvent,
        topic: Optional[EventTopic] = None,
    ) -> str:
        """
        Publish event using next publisher in pool.

        Args:
            event: Event to publish
            topic: Optional topic override

        Returns:
            Event ID
        """
        publisher = self.publishers[self.current_index % len(self.publishers)]
        self.current_index += 1
        return await publisher.publish_event(event, topic)
