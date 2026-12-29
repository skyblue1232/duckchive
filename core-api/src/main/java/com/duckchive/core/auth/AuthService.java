package com.duckchive.core.auth;

import java.util.UUID;
import java.util.regex.Pattern;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.duckchive.core.auth.User.PublicUser;
import com.duckchive.core.common.ApiException;
import com.duckchive.core.common.Times;

@Service
public class AuthService {

	private static final Pattern USERNAME = Pattern.compile("^[a-z0-9_]{4,20}$");

	private final UserRepository users;
	private final PasswordEncoder encoder;
	private final JwtService jwt;

	public AuthService(UserRepository users, PasswordEncoder encoder, JwtService jwt) {
		this.users = users;
		this.encoder = encoder;
		this.jwt = jwt;
	}

	public record TokenResponse(String token, PublicUser user) {
	}

	@Transactional
	public TokenResponse signup(String rawUsername, String password, String rawNickname) {
		String username = rawUsername.strip().toLowerCase();
		String nickname = rawNickname.strip();
		if (!USERNAME.matcher(username).matches()) {
			throw ApiException.badRequest("아이디는 영문 소문자·숫자·_ 4~20자로 만들어 주세요.");
		}
		if (password.length() < 8) {
			throw ApiException.badRequest("비밀번호는 8자 이상이어야 해요.");
		}
		if (nickname.isEmpty() || nickname.length() > 12) {
			throw ApiException.badRequest("닉네임은 1~12자로 적어 주세요.");
		}
		if (users.existsByUsername(username)) {
			throw ApiException.conflict("이미 쓰고 있는 아이디예요.");
		}
		if (users.existsByNickname(nickname)) {
			throw ApiException.conflict("이미 쓰고 있는 닉네임이에요.");
		}
		String id = "u-" + UUID.randomUUID().toString().replace("-", "").substring(0, 10);
		User user = new User(id, username, nickname, encoder.encode(password), "", Times.now());
		try {
			users.saveAndFlush(user);
		}
		catch (DataIntegrityViolationException e) {
			// 같은 아이디로 동시에 가입하면 위 검사를 둘 다 통과할 수 있다 → UNIQUE 제약이 막고 409 로 돌려준다
			throw ApiException.conflict("이미 쓰고 있는 아이디나 닉네임이에요.");
		}
		return new TokenResponse(jwt.issue(id), user.toPublic());
	}

	@Transactional
	public TokenResponse login(String rawUsername, String password) {
		User user = users.findByUsername(rawUsername.strip().toLowerCase()).orElse(null);
		// 아이디 존재 여부를 구분해 알려 주지 않는다 (계정 열거 방지)
		if (user == null || !encoder.matches(password, user.getPasswordHash())) {
			throw ApiException.unauthorized("아이디 또는 비밀번호가 맞지 않아요.");
		}
		if (encoder.upgradeEncoding(user.getPasswordHash())) {
			user.upgradePassword(encoder.encode(password));
		}
		return new TokenResponse(jwt.issue(user.getId()), user.toPublic());
	}

	@Transactional(readOnly = true)
	public PublicUser get(String userId) {
		return users.findById(userId).map(User::toPublic).orElseThrow(() -> ApiException.unauthorized("로그인이 필요해요."));
	}

	@Transactional
	public PublicUser updateProfile(String userId, String nickname, String bio) {
		User user = users.findById(userId).orElseThrow(() -> ApiException.unauthorized("로그인이 필요해요."));
		if (nickname != null) {
			String n = nickname.strip();
			if (n.isEmpty() || n.length() > 12) {
				throw ApiException.badRequest("닉네임은 1~12자로 적어 주세요.");
			}
			if (users.existsByNicknameAndIdNot(n, userId)) {
				throw ApiException.conflict("이미 쓰고 있는 닉네임이에요.");
			}
			user.changeNickname(n);
		}
		if (bio != null) {
			String b = bio.strip();
			user.changeBio(b.length() > 80 ? b.substring(0, 80) : b);
		}
		return user.toPublic();
	}

}
