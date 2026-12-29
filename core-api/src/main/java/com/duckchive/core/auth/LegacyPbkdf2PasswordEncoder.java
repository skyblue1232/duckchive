package com.duckchive.core.auth;

import java.security.MessageDigest;
import java.security.spec.InvalidKeySpecException;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

import org.springframework.security.crypto.password.PasswordEncoder;

/**
 * FastAPI 시절 비밀번호 해시 검증기 (이관한 회원용).
 * <p>저장 형식 {@code {pbkdf2-legacy}<salt hex>$<hash hex>} — PBKDF2-HMAC-SHA256, 12만 회, 32바이트.
 * 검증만 한다. 로그인에 성공하면 {@link AuthService} 가 BCrypt 로 다시 저장하므로 새 해시는 만들지 않는다.
 */
public class LegacyPbkdf2PasswordEncoder implements PasswordEncoder {

	public static final String ID = "pbkdf2-legacy";
	private static final int ITERATIONS = 120_000;
	private static final int KEY_BITS = 256;
	private static final HexFormat HEX = HexFormat.of();

	public static String format(String saltHex, String hashHex) {
		return "{" + ID + "}" + saltHex + "$" + hashHex;
	}

	@Override
	public String encode(CharSequence rawPassword) {
		throw new UnsupportedOperationException("레거시 해시는 새로 만들지 않는다");
	}

	@Override
	public boolean matches(CharSequence rawPassword, String encoded) {
		if (rawPassword == null || encoded == null) {
			return false;
		}
		int sep = encoded.indexOf('$');
		if (sep <= 0) {
			return false;
		}
		try {
			byte[] salt = HEX.parseHex(encoded.substring(0, sep));
			byte[] expected = HEX.parseHex(encoded.substring(sep + 1));
			PBEKeySpec spec = new PBEKeySpec(rawPassword.toString().toCharArray(), salt, ITERATIONS, KEY_BITS);
			byte[] actual = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
			return MessageDigest.isEqual(expected, actual);
		}
		catch (IllegalArgumentException | NoSuchAlgorithmException | InvalidKeySpecException e) {
			return false;
		}
	}

}
