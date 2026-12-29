package com.duckchive.core.course;

import java.util.Collection;
import java.util.Map;

/**
 * 코스 표시 정보(미니 박스)를 가진 쪽. 운영에서는 AI 서버(FastAPI) 내부 API, 테스트에서는 가짜 구현.
 * 실패하면 {@link CourseSourceException} 을 던진다(타임아웃·연결 실패·5xx).
 */
public interface CourseSource {

	/** 찾은 코스만 id → 미니 박스로 돌려준다. 없는 id 는 결과에 없다. */
	Map<String, Map<String, Object>> fetch(Collection<String> ids);

	class CourseSourceException extends RuntimeException {

		public CourseSourceException(String message, Throwable cause) {
			super(message, cause);
		}

	}

}
