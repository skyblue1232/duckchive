package com.duckchive.core.community;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface PostRepository extends JpaRepository<Post, Long> {

	/** 조회 수는 읽고-더하고-쓰지 않고 DB 에서 한 번에 올린다 (동시 조회에도 누락 없음). */
	@Modifying
	@Query(value = "UPDATE posts SET views = views + 1 WHERE id = :id", nativeQuery = true)
	int incrementViews(@Param("id") long id);

}
