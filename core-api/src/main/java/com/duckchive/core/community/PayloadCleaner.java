package com.duckchive.core.community;

import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.duckchive.core.common.ApiException;

/**
 * 글 종류별 요약 박스(payload) 정리 — 허용한 키만 남기고 길이를 자른다. 필수 값이 없으면 400.
 * <ul>
 * <li>challenge: goal 필수, duration(day·week·month·long)</li>
 * <li>place(투어): place_name 필수, 촬영지는 work 필수</li>
 * <li>dukku: target 필수, kind(combo·sonminsu·deco), items ≤ 8</li>
 * </ul>
 */
final class PayloadCleaner {

	private PayloadCleaner() {
	}

	static Map<String, Object> clean(String postType, Map<String, Object> payload) {
		Map<String, Object> p = payload == null ? Map.of() : payload;
		return switch (postType) {
			case "challenge" -> challenge(p);
			case "place" -> place(p);
			case "dukku" -> dukku(p);
			default -> new LinkedHashMap<>();
		};
	}

	private static Map<String, Object> challenge(Map<String, Object> p) {
		if (s(p, "goal", 60).isEmpty()) {
			throw ApiException.badRequest("챌린지 목표를 적어 주세요. 예: 정상 가서 라면 먹기");
		}
		int diff;
		try {
			diff = Math.min(3, Math.max(1, Integer.parseInt(String.valueOf(p.getOrDefault("difficulty", 1)))));
		}
		catch (NumberFormatException e) {
			diff = 1;
		}
		Object d = p.get("duration");
		String dur = d instanceof String ds && Boards.DURATIONS.containsKey(ds) ? ds : "day";
		Map<String, Object> out = new LinkedHashMap<>();
		out.put("goal", s(p, "goal", 60));
		out.put("duration", dur);
		out.put("duration_kind_label", Boards.DURATIONS.get(dur));
		String label = s(p, "duration_label", 20);
		out.put("duration_label", label.isEmpty() ? Boards.DURATIONS.get(dur) : label);
		out.put("place", s(p, "place", 60));
		out.put("rules", list(p.get("rules"), 40, 5));
		out.put("difficulty", diff);
		out.put("period", s(p, "period", 30));
		out.put("reward", s(p, "reward", 40));
		return out;
	}

	private static Map<String, Object> place(Map<String, Object> p) {
		Object t = p.get("tour_type");
		String tt = t instanceof String ts && Boards.TOUR_TYPES.containsKey(ts) ? ts
				: (s(p, "work", 60).isEmpty() ? "saengka" : "sungji");
		if (s(p, "place_name", 60).isEmpty()) {
			throw ApiException.badRequest("장소 이름을 적어 주세요.");
		}
		if ("filming".equals(tt) && s(p, "work", 60).isEmpty()) {
			throw ApiException.badRequest("촬영지는 작품(뮤비·드라마·영화) 이름을 적어 주세요.");
		}
		Object w = p.get("work_type");
		String wt = w instanceof String ws && Boards.WORK_TYPES.containsKey(ws) ? ws : "etc";
		Map<String, Object> out = new LinkedHashMap<>();
		out.put("tour_type", tt);
		out.put("tour_type_label", Boards.TOUR_TYPES.get(tt));
		out.put("work", s(p, "work", 60));
		out.put("work_type", wt);
		out.put("work_type_label", s(p, "work", 60).isEmpty() ? "" : Boards.WORK_TYPES.get(wt));
		out.put("scene", s(p, "scene", 80));
		out.put("place_name", s(p, "place_name", 60));
		out.put("address", s(p, "address", 80));
		out.put("tip", s(p, "tip", 80));
		for (String k : List.of("lat", "lng")) {
			if (p.get(k) instanceof Number n && !(p.get(k) instanceof Boolean)) {
				out.put(k, n.doubleValue());
			}
		}
		return out;
	}

	private static Map<String, Object> dukku(Map<String, Object> p) {
		Object k = p.get("kind");
		String kind = k instanceof String ks && Boards.DUKKU_KINDS.containsKey(ks) ? ks : "combo";
		if (s(p, "target", 60).isEmpty()) {
			throw ApiException.badRequest("무엇을 따라 했는지 적어 주세요. 예: 불닭 들기름 막국수");
		}
		Map<String, Object> out = new LinkedHashMap<>();
		out.put("kind", kind);
		out.put("kind_label", Boards.DUKKU_KINDS.get(kind));
		out.put("target", s(p, "target", 60));
		out.put("source", s(p, "source", 80));
		out.put("items", list(p.get("items"), 30, 8));
		out.put("tip", s(p, "tip", 80));
		return out;
	}

	private static String s(Map<String, Object> p, String key, int max) {
		Object v = p.get(key);
		if (v == null || Boolean.FALSE.equals(v)) {
			return "";
		}
		String str = String.valueOf(v).strip();
		return str.length() > max ? str.substring(0, max) : str;
	}

	private static List<String> list(Object v, int maxLen, int maxItems) {
		List<String> out = new ArrayList<>();
		if (v instanceof Collection<?> c) {
			for (Object o : c) {
				String s = String.valueOf(o).strip();
				if (!s.isEmpty() && out.size() < maxItems) {
					out.add(s.length() > maxLen ? s.substring(0, maxLen) : s);
				}
			}
		}
		return out;
	}

}
