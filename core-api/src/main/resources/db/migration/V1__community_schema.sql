-- 덕카이브 core-api 스키마 (PostgreSQL)
-- FastAPI 시절 SQLite 스키마를 옮기면서 바꾼 점
--  * 시간은 TEXT(ISO 문자열) → timestamptz
--  * 반응(공감·담기·챌린지 참여) 은 (post_id, user_id) 복합 PK 로 중복을 DB 가 막는다 → 동시 요청에도 수치가 틀어지지 않음
--  * 코스 본문은 AI 서버(FastAPI)가 가진다. 여기서는 course_id 만 들고, 표시용 정보는 내부 API 로 가져온다 (FK 없음)

CREATE TABLE users (
  id            VARCHAR(32)  PRIMARY KEY,
  username      VARCHAR(20)  NOT NULL UNIQUE,
  nickname      VARCHAR(12)  NOT NULL UNIQUE,
  password_hash VARCHAR(200) NOT NULL,          -- {bcrypt}… 또는 이관한 {pbkdf2-legacy}salt$hash
  bio           VARCHAR(80)  NOT NULL DEFAULT '',
  created_at    TIMESTAMPTZ  NOT NULL
);

CREATE TABLE boards (
  id          VARCHAR(20) PRIMARY KEY,
  name        VARCHAR(20) NOT NULL,
  post_type   VARCHAR(20) NOT NULL,
  description VARCHAR(100) NOT NULL,
  sort        INT NOT NULL
);

CREATE TABLE posts (
  id         BIGSERIAL PRIMARY KEY,
  board_id   VARCHAR(20) NOT NULL REFERENCES boards(id),
  user_id    VARCHAR(32) NOT NULL REFERENCES users(id),
  type       VARCHAR(20) NOT NULL,
  title      VARCHAR(60) NOT NULL,
  body       TEXT        NOT NULL,
  payload    TEXT        NOT NULL DEFAULT '{}',
  anonymous  BOOLEAN     NOT NULL DEFAULT FALSE,
  views      INT         NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX idx_posts_board   ON posts(board_id, id DESC);
CREATE INDEX idx_posts_user    ON posts(user_id);
CREATE INDEX idx_posts_created ON posts(created_at);

CREATE TABLE post_courses (
  post_id   BIGINT      NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  course_id VARCHAR(80) NOT NULL,
  position  INT         NOT NULL,
  PRIMARY KEY (post_id, course_id)
);
CREATE INDEX idx_post_courses_course ON post_courses(course_id);

CREATE TABLE post_likes (
  post_id    BIGINT      NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  user_id    VARCHAR(32) NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (post_id, user_id)
);

CREATE TABLE post_saves (
  post_id    BIGINT      NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  user_id    VARCHAR(32) NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (post_id, user_id)
);

CREATE TABLE challenge_joins (
  post_id    BIGINT      NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  user_id    VARCHAR(32) NOT NULL REFERENCES users(id),
  status     VARCHAR(10) NOT NULL DEFAULT 'joined',
  created_at TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (post_id, user_id)
);
CREATE INDEX idx_challenge_user ON challenge_joins(user_id, status);

CREATE TABLE comments (
  id         BIGSERIAL PRIMARY KEY,
  post_id    BIGINT      NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  user_id    VARCHAR(32) NOT NULL REFERENCES users(id),
  parent_id  BIGINT REFERENCES comments(id),
  body       VARCHAR(500) NOT NULL,
  anonymous  BOOLEAN     NOT NULL DEFAULT FALSE,
  deleted    BOOLEAN     NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX idx_comments_post ON comments(post_id, id);
CREATE INDEX idx_comments_user ON comments(user_id);

CREATE TABLE saved_courses (
  user_id        VARCHAR(32) NOT NULL REFERENCES users(id),
  course_id      VARCHAR(80) NOT NULL,
  source_post_id BIGINT REFERENCES posts(id) ON DELETE SET NULL,
  created_at     TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (user_id, course_id)
);

CREATE TABLE messages (
  id          BIGSERIAL PRIMARY KEY,
  sender_id   VARCHAR(32) NOT NULL REFERENCES users(id),
  receiver_id VARCHAR(32) NOT NULL REFERENCES users(id),
  body        VARCHAR(500) NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL,
  read_at     TIMESTAMPTZ
);
CREATE INDEX idx_messages_pair     ON messages(sender_id, receiver_id, id);
CREATE INDEX idx_messages_receiver ON messages(receiver_id, read_at);
