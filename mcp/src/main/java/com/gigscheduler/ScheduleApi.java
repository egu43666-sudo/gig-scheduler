package com.gigscheduler;

import com.fasterxml.jackson.databind.JsonNode;

/** The gig scheduler, as the MCP server sees it. Tests use a fake one. */
interface ScheduleApi {

    /** What came back: an HTTP status code such as 202 or 404, and the JSON body. */
    record Answer(int status, JsonNode body) {}

    /**
     * Sends one request to the scheduler.
     *
     * @param method "POST" to start a schedule, or "GET" to check on one
     * @param body   the request as JSON, or null for GET
     * @param id     the job ID, or null for POST
     */
    Answer call(String method, String body, String id) throws Exception;
}
