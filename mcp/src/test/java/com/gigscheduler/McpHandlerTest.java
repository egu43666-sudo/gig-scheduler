package com.gigscheduler;

import com.amazonaws.services.lambda.runtime.events.APIGatewayProxyRequestEvent;
import com.amazonaws.services.lambda.runtime.events.APIGatewayProxyResponseEvent;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;

import java.time.Duration;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

class McpHandlerTest {

    private static final ObjectMapper JSON = new ObjectMapper();
    private static final String WORKING = "{\"id\":\"abc\",\"status\":\"working\"}";

    /** Gives back prepared answers in order, repeating the last one, and remembers every call. */
    private static class FakeScheduler implements ScheduleApi {
        final Deque<Answer> answers = new ArrayDeque<>();
        final List<String> calls = new ArrayList<>();

        FakeScheduler answer(int status, String body) throws Exception {
            answers.add(new Answer(status, JSON.readTree(body)));
            return this;
        }

        @Override
        public Answer call(String method, String body, String id) {
            calls.add(method + " " + (body == null ? id : body));
            return answers.size() > 1 ? answers.poll() : answers.peek();
        }
    }

    private final FakeScheduler scheduler = new FakeScheduler();
    private final McpHandler handler = new McpHandler(scheduler, Duration.ofMillis(200), Duration.ofMillis(10));

    private APIGatewayProxyResponseEvent send(String method, String body) {
        return handler.handleRequest(new APIGatewayProxyRequestEvent().withHttpMethod(method).withBody(body), null);
    }

    private JsonNode rpc(String method, String params) throws Exception {
        APIGatewayProxyResponseEvent response = send("POST",
                "{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"" + method + "\",\"params\":" + params + "}");
        assertEquals(200, response.getStatusCode());
        JsonNode reply = JSON.readTree(response.getBody());
        assertEquals(7, reply.path("id").asInt());
        return reply;
    }

    private JsonNode callTool(String name, String arguments) throws Exception {
        return rpc("tools/call", "{\"name\":\"" + name + "\",\"arguments\":" + arguments + "}").path("result");
    }

    @Test
    void initializeKeepsClaudesVersionWhenSupported() throws Exception {
        assertEquals("2025-06-18", rpc("initialize", "{\"protocolVersion\":\"2025-06-18\"}")
                .at("/result/protocolVersion").asText());
        assertEquals(McpHandler.LATEST_VERSION, rpc("initialize", "{\"protocolVersion\":\"1999-01-01\"}")
                .at("/result/protocolVersion").asText());
    }

    @Test
    void listsBothTools() throws Exception {
        JsonNode tools = rpc("tools/list", "{}").at("/result/tools");
        assertEquals(2, tools.size());
        assertEquals("start_gig_schedule", tools.at("/0/name").asText());
        assertEquals("get_gig_schedule", tools.at("/1/name").asText());
    }

    @Test
    void startSendsTheInputAndReturnsTheId() throws Exception {
        scheduler.answer(202, WORKING);
        String input = "{\"metro\":\"San Diego, CA\",\"gigs\":[\"rideshare\"]}";
        JsonNode result = callTool("start_gig_schedule", input);
        assertFalse(result.path("isError").asBoolean());
        assertEquals("abc", result.at("/structuredContent/id").asText());
        assertEquals(List.of("POST " + input), scheduler.calls);
    }

    @Test
    void badInputIsAToolErrorClaudeCanRead() throws Exception {
        scheduler.answer(400, "{\"error\":\"Bad request\",\"problems\":[\"gigs: too short\"]}");
        JsonNode result = callTool("start_gig_schedule", "{\"metro\":\"San Diego, CA\",\"gigs\":[]}");
        assertTrue(result.path("isError").asBoolean());
        assertTrue(result.at("/content/0/text").asText().contains("gigs: too short"));
    }

    @Test
    void getWaitsUntilTheScheduleIsDone() throws Exception {
        scheduler.answer(200, WORKING).answer(200, WORKING)
                .answer(200, "{\"id\":\"abc\",\"status\":\"done\",\"schedule\":{\"total_income\":5}}");
        JsonNode result = callTool("get_gig_schedule", "{\"id\":\"abc\"}");
        assertEquals(5, result.at("/structuredContent/schedule/total_income").asInt());
        assertEquals(List.of("GET abc", "GET abc", "GET abc"), scheduler.calls);
    }

    @Test
    void getStopsWaitingAndSaysStillWorking() throws Exception {
        scheduler.answer(200, WORKING);
        long start = System.nanoTime();
        JsonNode result = callTool("get_gig_schedule", "{\"id\":\"abc\"}");
        assertTrue(Duration.ofNanos(System.nanoTime() - start).toMillis() < 2000);
        assertEquals("working", result.at("/structuredContent/status").asText());
        assertFalse(result.path("isError").asBoolean());
    }

    @Test
    void failedJobAndUnknownIdAreErrors() throws Exception {
        scheduler.answer(200, "{\"id\":\"abc\",\"status\":\"failed\",\"error\":\"Please try again.\"}")
                .answer(404, "{\"error\":\"No schedule with that ID\"}");
        assertTrue(callTool("get_gig_schedule", "{\"id\":\"abc\"}").path("isError").asBoolean());
        assertTrue(callTool("get_gig_schedule", "{\"id\":\"nope\"}").path("isError").asBoolean());
    }

    @Test
    void missingIdUnknownToolAndUnknownMethodAreRejected() throws Exception {
        assertEquals(-32602, rpc("tools/call", "{\"name\":\"get_gig_schedule\"}").at("/error/code").asInt());
        assertEquals(-32602, rpc("tools/call", "{\"name\":\"hack\"}").at("/error/code").asInt());
        assertEquals(-32601, rpc("nope", "{}").at("/error/code").asInt());
        assertTrue(scheduler.calls.isEmpty());
    }

    @Test
    void handlesNotificationsGetRequestsAndBadJson() throws Exception {
        assertEquals(202, send("POST", "{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}").getStatusCode());
        assertEquals(405, send("GET", null).getStatusCode());
        assertEquals(-32700, JSON.readTree(send("POST", "{oops").getBody()).at("/error/code").asInt());
        assertEquals(-32600, JSON.readTree(send("POST", null).getBody()).at("/error/code").asInt());
    }
}
