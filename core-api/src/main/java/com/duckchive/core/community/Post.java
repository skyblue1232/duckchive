package com.duckchive.core.community;

import java.time.OffsetDateTime;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

/**
 * 게시글 (쓰기 모델). 목록·상세·랭킹 같은 읽기는 집계 쿼리로 한 번에 만든다({@link PostQueryService}) —
 * 엔티티 연관관계를 따라가며 글마다 카운트를 세면 N+1 이 생기기 때문.
 */
@Entity
@Table(name = "posts")
public class Post {

	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	@Column(name = "board_id", nullable = false)
	private String boardId;

	@Column(name = "user_id", nullable = false)
	private String userId;

	@Column(nullable = false)
	private String type;

	@Column(nullable = false)
	private String title;

	@Column(nullable = false)
	private String body;

	/** 글 종류별 요약 박스 JSON ({@link PayloadCleaner} 로 정리한 값) */
	@Column(nullable = false)
	private String payload;

	@Column(nullable = false)
	private boolean anonymous;

	@Column(nullable = false)
	private int views;

	@Column(name = "created_at", nullable = false)
	private OffsetDateTime createdAt;

	@Column(name = "updated_at", nullable = false)
	private OffsetDateTime updatedAt;

	protected Post() {
	}

	public Post(String boardId, String userId, String type, String title, String body, String payload, boolean anonymous,
			OffsetDateTime now) {
		this.boardId = boardId;
		this.userId = userId;
		this.type = type;
		this.title = title;
		this.body = body;
		this.payload = payload;
		this.anonymous = anonymous;
		this.views = 0;
		this.createdAt = now;
		this.updatedAt = now;
	}

	public Long getId() {
		return id;
	}

	public String getUserId() {
		return userId;
	}

	public String getType() {
		return type;
	}

	public String getTitle() {
		return title;
	}

	public boolean isOwnedBy(String uid) {
		return userId.equals(uid);
	}

	public void edit(String title, String body, String payload, OffsetDateTime now) {
		if (title != null) {
			this.title = title;
		}
		if (body != null) {
			this.body = body;
		}
		if (payload != null) {
			this.payload = payload;
		}
		this.updatedAt = now;
	}

}
