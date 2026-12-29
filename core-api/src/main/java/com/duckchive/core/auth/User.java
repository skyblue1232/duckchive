package com.duckchive.core.auth;

import java.time.OffsetDateTime;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "users")
public class User {

	@Id
	private String id;

	@Column(nullable = false, unique = true)
	private String username;

	@Column(nullable = false, unique = true)
	private String nickname;

	@Column(name = "password_hash", nullable = false)
	private String passwordHash;

	@Column(nullable = false)
	private String bio = "";

	@Column(name = "created_at", nullable = false)
	private OffsetDateTime createdAt;

	protected User() {
	}

	public User(String id, String username, String nickname, String passwordHash, String bio, OffsetDateTime createdAt) {
		this.id = id;
		this.username = username;
		this.nickname = nickname;
		this.passwordHash = passwordHash;
		this.bio = bio == null ? "" : bio;
		this.createdAt = createdAt;
	}

	public String getId() {
		return id;
	}

	public String getUsername() {
		return username;
	}

	public String getNickname() {
		return nickname;
	}

	public String getPasswordHash() {
		return passwordHash;
	}

	public String getBio() {
		return bio;
	}

	public OffsetDateTime getCreatedAt() {
		return createdAt;
	}

	public void changeNickname(String nickname) {
		this.nickname = nickname;
	}

	public void changeBio(String bio) {
		this.bio = bio;
	}

	/** 레거시 해시(PBKDF2)로 로그인에 성공하면 새 해시(BCrypt)로 바꿔 둔다. */
	public void upgradePassword(String newHash) {
		this.passwordHash = newHash;
	}

	public PublicUser toPublic() {
		return new PublicUser(id, username, nickname, bio);
	}

	public record PublicUser(String id, String username, String nickname, String bio) {
	}

}
