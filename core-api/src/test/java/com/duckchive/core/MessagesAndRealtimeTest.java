package com.duckchive.core;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.URI;
import java.util.Map;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

import tools.jackson.databind.JsonNode;

import org.junit.jupiter.api.Test;

import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.client.standard.StandardWebSocketClient;
import org.springframework.web.socket.handler.TextWebSocketHandler;

import com.duckchive.core.support.IntegrationTest;
import com.duckchive.core.support.TestApi;

class MessagesAndRealtimeTest extends IntegrationTest {

	@Test
	void messagesThreadsUnreadAndRead() {
		TestApi toma = login("tomaduck");
		JsonNode threads = toma.get("/api/messages").json();
		long unread0 = threads.path("unread").asLong();
		TestApi neu = signup();
		JsonNode sent = neu.post("/api/messages", Map.of("to", "u-toma", "body", "안녕하세요")).json();
		assertThat(sent.path("mine").asBoolean()).isTrue();
		assertThat(toma.get("/api/messages/unread").json().path("unread").asLong()).isEqualTo(unread0 + 1);
		JsonNode t = toma.get("/api/messages/" + userId(neu)).json();
		JsonNode msgs = t.path("messages");
		assertThat(msgs.get(msgs.size() - 1).path("body").asString()).isEqualTo("안녕하세요");
		assertThat(t.path("marked_read").asInt()).isEqualTo(1);
		assertThat(toma.get("/api/messages/unread").json().path("unread").asLong()).isEqualTo(unread0);
		assertThat(neu.post("/api/messages", Map.of("to", userId(neu), "body", "나")).status()).isEqualTo(400);
		assertThat(neu.post("/api/messages", Map.of("to", "u-nobody", "body", "누구")).status()).isEqualTo(404);
	}

	@Test
	void websocketDmCommentAndNotify() throws Exception {
		TestApi toma = login("tomaduck");
		TestApi photo = login("photocard_kim");
		TestApi neu = signup();
		long pid = toma.get("/api/community/posts?author=u-toma").json().path("posts").get(0).path("id").asLong();

		Client wsToma = connect(toma.token());
		Client wsPhoto = connect(photo.token());
		JsonNode hello = wsToma.next("hello");
		assertThat(hello.path("user_id").asString()).isEqualTo("u-toma");
		assertThat(wsPhoto.next("hello").path("user_id").asString()).isEqualTo("u-photo");
		wsPhoto.send("{\"type\":\"sub\",\"post_id\":" + pid + "}");
		wsPhoto.send("{\"type\":\"ping\"}");
		wsPhoto.next("pong"); // sub 처리 완료 보장

		neu.post("/api/messages", Map.of("to", "u-toma", "body", "실시간?"));
		JsonNode dm = wsToma.next("dm:new");
		assertThat(dm.path("message").path("body").asString()).isEqualTo("실시간?");
		assertThat(dm.path("message").path("mine").asBoolean()).isFalse();

		neu.post("/api/community/posts/" + pid + "/comments", Map.of("body", "실시간 댓글"));
		JsonNode live = wsPhoto.next("comment:new");
		assertThat(live.path("comment").path("body").asString()).isEqualTo("실시간 댓글");
		assertThat(live.path("comment").path("author").path("is_me").asBoolean()).isFalse();
		assertThat(wsPhoto.next("post:counts").path("post_id").asLong()).isEqualTo(pid);
		JsonNode note = wsToma.next("notify");
		assertThat(note.path("kind").asString()).isEqualTo("comment");
		assertThat(note.path("post_id").asLong()).isEqualTo(pid);

		wsToma.close();
		wsPhoto.close();
	}

	@Test
	void guestWebsocketCannotSubscribePostRoomWhenMemberOnly() throws Exception {
		TestApi toma = login("tomaduck");
		long pid = toma.get("/api/community/posts?author=u-toma").json().path("posts").get(0).path("id").asLong();
		Client g = connect(null);
		assertThat(g.next("hello").path("user_id").isNull()).isTrue();
		g.send("{\"type\":\"sub\",\"post_id\":" + pid + "}");
		g.send("{\"type\":\"ping\"}");
		g.next("pong");
		toma.post("/api/community/posts/" + pid + "/comments", Map.of("body", "게스트는 못 받음"));
		assertThat(g.poll(700)).isNull();
		g.close();
	}

	// ---- 작은 WebSocket 클라이언트 ----

	private Client connect(String token) throws Exception {
		Client c = new Client();
		String url = "ws://localhost:" + port + "/api/ws" + (token == null ? "" : "?token=" + token);
		c.session = new StandardWebSocketClient().execute(c, null, URI.create(url)).get(5, TimeUnit.SECONDS);
		return c;
	}

	static class Client extends TextWebSocketHandler {

		final BlockingQueue<JsonNode> inbox = new LinkedBlockingQueue<>();
		WebSocketSession session;

		@Override
		protected void handleTextMessage(WebSocketSession s, TextMessage m) {
			inbox.add(TestApi.JSON.readTree(m.getPayload()));
		}

		void send(String text) throws Exception {
			session.sendMessage(new TextMessage(text));
		}

		JsonNode next(String type) throws InterruptedException {
			long until = System.currentTimeMillis() + 5000;
			while (System.currentTimeMillis() < until) {
				JsonNode ev = inbox.poll(200, TimeUnit.MILLISECONDS);
				if (ev != null && type.equals(ev.path("type").asString())) {
					return ev;
				}
			}
			throw new AssertionError(type + " 이벤트가 오지 않음");
		}

		JsonNode poll(long ms) throws InterruptedException {
			long until = System.currentTimeMillis() + ms;
			while (System.currentTimeMillis() < until) {
				JsonNode ev = inbox.poll(100, TimeUnit.MILLISECONDS);
				if (ev != null && !"presence".equals(ev.path("type").asString())) {
					return ev;
				}
			}
			return null;
		}

		void close() throws Exception {
			session.close();
		}

	}

}
