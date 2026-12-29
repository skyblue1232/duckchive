package com.duckchive.core;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

/**
 * 덕카이브 core-api.
 * <p>회원·커뮤니티·쪽지·실시간(WebSocket)을 맡는다. AI 대화·일정·코스는 FastAPI 에이전트 서버가 맡고,
 * 여기서는 코스 표시 정보만 내부 API 로 가져온다({@link com.duckchive.core.course.CourseCatalog}).
 */
@SpringBootApplication
@ConfigurationPropertiesScan
public class CoreApiApplication {

	public static void main(String[] args) {
		SpringApplication.run(CoreApiApplication.class, args);
	}

}
