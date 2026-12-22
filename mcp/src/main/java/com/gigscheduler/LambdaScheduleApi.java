package com.gigscheduler;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import software.amazon.awssdk.core.SdkBytes;
import software.amazon.awssdk.services.lambda.LambdaClient;
import software.amazon.awssdk.services.lambda.model.InvokeResponse;

/** Runs the fast Python Lambda (api.py) directly, with the same kind of event API Gateway sends it. */
final class LambdaScheduleApi implements ScheduleApi {

    private static final ObjectMapper JSON = new ObjectMapper();

    private final LambdaClient lambda;
    private final String functionName;

    LambdaScheduleApi(LambdaClient lambda, String functionName) {
        this.lambda = lambda;
        this.functionName = functionName;
    }

    @Override
    public Answer call(String method, String body, String id) throws Exception {
        ObjectNode event = JSON.createObjectNode();
        event.put("httpMethod", method);
        event.put("body", body);
        event.putObject("pathParameters").put("id", id);

        InvokeResponse response = lambda.invoke(request -> request
                .functionName(functionName)
                .payload(SdkBytes.fromUtf8String(event.toString())));
        if (response.functionError() != null) {
            throw new IllegalStateException("The scheduler Lambda failed: " + response.functionError());
        }

        JsonNode answer = JSON.readTree(response.payload().asUtf8String());
        return new Answer(answer.path("statusCode").asInt(), JSON.readTree(answer.path("body").asText()));
    }
}
