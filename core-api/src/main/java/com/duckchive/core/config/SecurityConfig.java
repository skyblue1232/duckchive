package com.duckchive.core.config;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.DelegatingPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.AuthenticationEntryPoint;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;

import com.duckchive.core.auth.JwtAuthenticationFilter;
import com.duckchive.core.auth.JwtService;
import com.duckchive.core.auth.LegacyPbkdf2PasswordEncoder;
import com.duckchive.core.auth.UserRepository;

/**
 * 인가 규칙 (FastAPI 시절과 같은 동작).
 * <ul>
 * <li>쓰기·반응·쪽지·내 정보: 로그인 필수</li>
 * <li>커뮤니티 읽기: MEMBER_ONLY=true(기본)면 회원만, 게시판 목록(이름·글 수)은 누구나</li>
 * <li>WebSocket 핸드셰이크는 열어 두고, 토큰 검사는 핸들러에서 한다 (쿼리스트링 토큰)</li>
 * </ul>
 */
@Configuration(proxyBeanMethods = false)
public class SecurityConfig {

	@Bean
	SecurityFilterChain api(HttpSecurity http, JwtService jwt, UserRepository users, AppProperties props) throws Exception {
		boolean memberOnly = props.auth().memberOnly();
		http.csrf(AbstractHttpConfigurer::disable)
			.cors(c -> c.configurationSource(cors(props)))
			.httpBasic(AbstractHttpConfigurer::disable)
			.formLogin(AbstractHttpConfigurer::disable)
			.logout(AbstractHttpConfigurer::disable)
			.requestCache(AbstractHttpConfigurer::disable)
			.sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
			.addFilterBefore(new JwtAuthenticationFilter(jwt, users), UsernamePasswordAuthenticationFilter.class)
			.exceptionHandling(e -> e.authenticationEntryPoint(entryPoint()))
			.authorizeHttpRequests(a -> {
				a.requestMatchers("/actuator/health/**", "/actuator/info", "/actuator/prometheus", "/actuator/metrics/**")
					.permitAll();
				a.requestMatchers("/api/ws", "/error").permitAll();
				a.requestMatchers(HttpMethod.POST, "/api/auth/signup", "/api/auth/login").permitAll();
				a.requestMatchers(HttpMethod.GET, "/api/community/boards").permitAll();
				a.requestMatchers(HttpMethod.GET, "/api/community/saved-courses").authenticated();
				if (memberOnly) {
					a.requestMatchers(HttpMethod.GET, "/api/community/**").authenticated();
				}
				else {
					a.requestMatchers(HttpMethod.GET, "/api/community/**").permitAll();
				}
				a.anyRequest().authenticated();
			});
		return http.build();
	}

	/** 401 본문도 {"detail": …}. 커뮤니티 읽기는 '회원 전용' 안내, 나머지는 '로그인 필요'. */
	private AuthenticationEntryPoint entryPoint() {
		return (req, res, ex) -> {
			boolean read = "GET".equals(req.getMethod()) && req.getRequestURI().startsWith("/api/community/")
					&& !req.getRequestURI().equals("/api/community/saved-courses");
			String msg = read ? "회원 전용 기능이에요. 로그인하면 쓸 수 있어요." : "로그인이 필요해요.";
			res.setStatus(401);
			res.setContentType(MediaType.APPLICATION_JSON_VALUE);
			res.setCharacterEncoding(StandardCharsets.UTF_8.name());
			res.getWriter().write("{\"detail\":\"" + msg + "\"}");
		};
	}

	private CorsConfigurationSource cors(AppProperties props) {
		CorsConfiguration c = new CorsConfiguration();
		c.setAllowedOrigins(props.corsOrigins());
		c.setAllowedMethods(List.of("GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"));
		c.setAllowedHeaders(List.of("*"));
		c.setExposedHeaders(List.of("X-Request-Id"));
		UrlBasedCorsConfigurationSource src = new UrlBasedCorsConfigurationSource();
		src.registerCorsConfiguration("/**", c);
		return src;
	}

	/**
	 * 새 비밀번호는 BCrypt. FastAPI 에서 이관한 회원은 {pbkdf2-legacy} 로 검증하고, 로그인 성공 시 BCrypt 로 바꾼다.
	 * (비밀번호 재설정 없이 해시 알고리즘을 무중단으로 바꾸는 방법)
	 */
	@Bean
	PasswordEncoder passwordEncoder() {
		DelegatingPasswordEncoder d = new DelegatingPasswordEncoder("bcrypt",
				Map.of("bcrypt", new BCryptPasswordEncoder(), LegacyPbkdf2PasswordEncoder.ID, new LegacyPbkdf2PasswordEncoder()));
		return d;
	}

}
