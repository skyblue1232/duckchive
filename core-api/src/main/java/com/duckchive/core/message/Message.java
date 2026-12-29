package com.duckchive.core.message;

import java.time.OffsetDateTime;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "messages")
public class Message {

	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	@Column(name = "sender_id", nullable = false)
	private String senderId;

	@Column(name = "receiver_id", nullable = false)
	private String receiverId;

	@Column(nullable = false)
	private String body;

	@Column(name = "created_at", nullable = false)
	private OffsetDateTime createdAt;

	@Column(name = "read_at")
	private OffsetDateTime readAt;

	protected Message() {
	}

	public Message(String senderId, String receiverId, String body, OffsetDateTime now) {
		this.senderId = senderId;
		this.receiverId = receiverId;
		this.body = body;
		this.createdAt = now;
	}

	public Long getId() {
		return id;
	}

	public MessageView view(String me) {
		return new MessageView(id, senderId, receiverId, body, createdAt, readAt, senderId.equals(me));
	}

	public record MessageView(long id, String senderId, String receiverId, String body, OffsetDateTime createdAt,
			OffsetDateTime readAt, boolean mine) {

		public MessageView forReceiver() {
			return new MessageView(id, senderId, receiverId, body, createdAt, readAt, false);
		}

	}

}
