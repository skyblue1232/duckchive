package com.duckchive.core.config;

import java.io.IOException;
import java.nio.file.Path;

import javax.sql.DataSource;

import com.zaxxer.hikari.HikariConfig;
import com.zaxxer.hikari.HikariDataSource;
import io.zonky.test.db.postgres.embedded.EmbeddedPostgres;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnClass;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;

/**
 * Docker 가 없는 개발 PC 에서도 진짜 PostgreSQL 로 돌리기 위한 설정 ({@code embedded-db} 프로필).
 * <p>PostgreSQL 바이너리를 내려받아 프로세스로 띄운다. 데이터는 {@code build/pgdata} 에 남아 재시작해도 유지된다.
 * 임베디드 PG 라이브러리는 developmentOnly 의존성이라 배포 jar 에는 들어가지 않는다(그래서 이 설정도 꺼진다).
 */
@Configuration(proxyBeanMethods = false)
@Profile("embedded-db")
@ConditionalOnClass(name = "io.zonky.test.db.postgres.embedded.EmbeddedPostgres")
public class EmbeddedPostgresConfig {

	@Bean(destroyMethod = "close")
	EmbeddedPostgres embeddedPostgres(@Value("${EMBEDDED_PG_DIR:build/pgdata}") String dir,
			@Value("${EMBEDDED_PG_PORT:54329}") int port) throws IOException {
		return EmbeddedPostgres.builder()
			.setDataDirectory(Path.of(dir))
			.setCleanDataDirectory(false)
			.setPort(port)
			.setServerConfig("max_connections", "200")
			.start();
	}

	@Bean
	DataSource dataSource(EmbeddedPostgres pg, @Value("${DB_POOL_SIZE:20}") int poolSize) {
		HikariConfig cfg = new HikariConfig();
		cfg.setJdbcUrl(pg.getJdbcUrl("postgres", "postgres"));
		cfg.setMaximumPoolSize(poolSize);
		cfg.setConnectionTimeout(3000);
		cfg.setPoolName("core-db");
		return new HikariDataSource(cfg);
	}

}
