package com.duckchive.core.common;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;

public final class Times {

	private Times() {
	}

	/** UTC 현재 시각 (PostgreSQL timestamptz 정밀도인 마이크로초로 자름). */
	public static OffsetDateTime now() {
		return OffsetDateTime.now(ZoneOffset.UTC).truncatedTo(ChronoUnit.MICROS);
	}

}
