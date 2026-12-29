package com.duckchive.core.message;

import java.util.LinkedHashMap;
import java.util.Map;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.duckchive.core.auth.CurrentUser;
import com.duckchive.core.message.Message.MessageView;
import com.duckchive.core.realtime.RealtimeHub;

@RestController
@RequestMapping("/api/messages")
public class MessageController {

	private final MessageService messages;
	private final RealtimeHub hub;

	public MessageController(MessageService messages, RealtimeHub hub) {
		this.messages = messages;
		this.hub = hub;
	}

	public record MessageIn(@NotNull String to, @NotNull @Size(min = 1, max = 500) String body) {
	}

	@GetMapping
	public Map<String, Object> threads() {
		String me = CurrentUser.require();
		Map<String, Object> out = new LinkedHashMap<>();
		out.put("threads", messages.threads(me, hub::online));
		out.put("unread", messages.unreadCount(me));
		return out;
	}

	@GetMapping("/unread")
	public Map<String, Object> unread() {
		return Map.of("unread", messages.unreadCount(CurrentUser.require()));
	}

	@GetMapping("/{peerId}")
	public Map<String, Object> thread(@PathVariable String peerId, @RequestParam(required = false) Long before) {
		Map<String, Object> data = messages.thread(CurrentUser.require(), peerId, before, 40);
		@SuppressWarnings("unchecked")
		Map<String, Object> peer = (Map<String, Object>) data.get("peer");
		peer.put("online", hub.online(peerId));
		return data;
	}

	@PostMapping
	@ResponseStatus(HttpStatus.CREATED)
	public MessageView send(@Valid @RequestBody MessageIn body) {
		return messages.send(CurrentUser.require(), body.to(), body.body());
	}

	@PostMapping("/{peerId}/read")
	public Map<String, Object> read(@PathVariable String peerId) {
		String me = CurrentUser.require();
		int n = messages.markRead(me, peerId);
		return Map.of("marked_read", n, "unread", messages.unreadCount(me));
	}

}
