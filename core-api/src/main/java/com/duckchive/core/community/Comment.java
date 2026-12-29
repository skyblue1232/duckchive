package com.duckchive.core.community;

import java.time.OffsetDateTime;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "comments")
public class Comment {

	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	@Column(name = "post_id", nullable = false)
	private Long postId;

	@Column(name = "user_id", nullable = false)
	private String userId;

	@Column(name = "parent_id")
	private Long parentId;

	@Column(nullable = false)
	private String body;

	@Column(nullable = false)
	private boolean anonymous;

	@Column(nullable = false)
	private boolean deleted;

	@Column(name = "created_at", nullable = false)
	private OffsetDateTime createdAt;

	protected Comment() {
	}

	public Comment(Long postId, String userId, Long parentId, String body, boolean anonymous, OffsetDateTime now) {
		this.postId = postId;
		this.userId = userId;
		this.parentId = parentId;
		this.body = body;
		this.anonymous = anonymous;
		this.deleted = false;
		this.createdAt = now;
	}

	public Long getId() {
		return id;
	}

	public Long getPostId() {
		return postId;
	}

	public String getUserId() {
		return userId;
	}

	public Long getParentId() {
		return parentId;
	}

	/** 답글이 달린 댓글도 지울 수 있게 행은 남기고 '삭제된 댓글'로 표시한다. */
	public void markDeleted() {
		this.deleted = true;
	}

}
