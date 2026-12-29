package com.duckchive.core.auth;

import java.util.Map;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.duckchive.core.auth.AuthService.TokenResponse;
import com.duckchive.core.message.MessageService;

@RestController
@RequestMapping("/api/auth")
public class AuthController {

	private final AuthService auth;
	private final MessageService messages;

	public AuthController(AuthService auth, MessageService messages) {
		this.auth = auth;
		this.messages = messages;
	}

	public record SignupIn(@NotNull @Size(min = 4, max = 20) String username, @NotNull @Size(min = 8, max = 72) String password,
			@NotNull @Size(min = 1, max = 12) String nickname) {
	}

	public record LoginIn(@NotNull @Size(min = 1, max = 20) String username, @NotNull @Size(min = 1, max = 72) String password) {
	}

	public record ProfilePatch(@Size(max = 12) String nickname, @Size(max = 80) String bio) {
	}

	/** 회원가입 후 바로 로그인 토큰을 준다. */
	@PostMapping("/signup")
	@ResponseStatus(HttpStatus.CREATED)
	public TokenResponse signup(@Valid @RequestBody SignupIn body) {
		return auth.signup(body.username(), body.password(), body.nickname());
	}

	@PostMapping("/login")
	public TokenResponse login(@Valid @RequestBody LoginIn body) {
		return auth.login(body.username(), body.password());
	}

	@GetMapping("/me")
	public Map<String, Object> me() {
		String uid = CurrentUser.require();
		return Map.of("user", auth.get(uid), "unread_messages", messages.unreadCount(uid));
	}

	@PatchMapping("/me")
	public Map<String, Object> patchMe(@Valid @RequestBody ProfilePatch body) {
		return Map.of("user", auth.updateProfile(CurrentUser.require(), body.nickname(), body.bio()));
	}

}
