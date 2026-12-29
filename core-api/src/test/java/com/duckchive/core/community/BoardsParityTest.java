package com.duckchive.core.community;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

/** 분류 라벨이 AI 서버(backend/app/domain/categories.py)와 같은지 — 한쪽만 바꾸면 실패한다. */
class BoardsParityTest {

	@Test
	void labelsMatchAgentTaxonomy() throws Exception {
		Path py = Path.of("..", "backend", "app", "domain", "categories.py");
		Assumptions.assumeTrue(Files.exists(py), "모노레포 밖에서 빌드할 때는 건너뜀");
		String src = Files.readString(py);
		for (Map<String, String> labels : java.util.List.of(Boards.TOUR_TYPES, Boards.DURATIONS, Boards.DUKKU_KINDS)) {
			for (Map.Entry<String, String> e : labels.entrySet()) {
				assertThat(src).as(e.getKey()).containsPattern("[\"']" + e.getKey() + "[\"']\\s*:\\s*[\"']" + e.getValue() + "[\"']");
			}
		}
	}

}
