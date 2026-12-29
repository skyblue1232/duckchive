package com.duckchive.core.support;

import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

import com.duckchive.core.course.CourseSource;

/**
 * 테스트용 AI 서버 대역. 'course-' 로 시작하는 id 는 있는 코스, 'missing' 이 들어가면 없는 코스.
 * {@link #failing} 을 켜면 장애(예외)를 흉내 낸다.
 */
public class FakeCourseSource implements CourseSource {

	public final AtomicInteger calls = new AtomicInteger();
	public final AtomicBoolean failing = new AtomicBoolean(false);

	@Override
	public Map<String, Map<String, Object>> fetch(Collection<String> ids) {
		calls.incrementAndGet();
		if (failing.get()) {
			throw new CourseSourceException("fake outage", new RuntimeException("down"));
		}
		Map<String, Map<String, Object>> out = new LinkedHashMap<>();
		for (String id : ids) {
			if (id.startsWith("course-") && !id.contains("missing")) {
				out.put(id, mini(id));
			}
		}
		return out;
	}

	public static Map<String, Object> mini(String id) {
		Map<String, Object> m = new LinkedHashMap<>();
		m.put("id", id);
		m.put("title", "코스 " + id);
		m.put("category", "course");
		m.put("category_label", "코스");
		m.put("subcategory", null);
		m.put("subcategory_label", "");
		m.put("duration_label", "");
		m.put("artist", "아이브");
		m.put("mission_count", 3);
		m.put("places", List.of("성수 벽돌골목", "카페 성수"));
		m.put("place_count", 2);
		m.put("total_min", 60);
		m.put("creator", "덕후");
		m.put("sample", false);
		return m;
	}

}
