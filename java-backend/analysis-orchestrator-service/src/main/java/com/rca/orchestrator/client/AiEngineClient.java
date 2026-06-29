package com.rca.orchestrator.client;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;

import java.util.Map;

/**
 * HTTP client that calls the Python FastAPI / LangGraph AI engine.
 * All LangGraph orchestration lives in Python; this client is the bridge.
 */
@Component
@RequiredArgsConstructor
@Slf4j
public class AiEngineClient {

    @Value("${ai-engine.base-url:http://localhost:8000}")
    private String aiEngineBaseUrl;

    private final WebClient.Builder webClientBuilder;

    private WebClient client() {
        return webClientBuilder.baseUrl(aiEngineBaseUrl).build();
    }

    /**
     * Start a new analysis — calls POST /analyze on the Python engine.
     * Returns the raw JSON response as a Map.
     */
    public Map<String, Object> startAnalysis(String incidentId, String description, boolean useHitl) {
        log.info("Calling AI engine to start analysis for incident: {}", incidentId);
        Map<String, Object> payload = Map.of(
                "incident_id", incidentId,
                "description", description,
                "use_hitl", useHitl
        );
        return client().post()
                .uri("/analyze")
                .bodyValue(payload)
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }

    /**
     * Get current state of an analysis from the Python engine.
     */
    public Map<String, Object> getAnalysisState(String incidentId) {
        log.info("Fetching analysis state for incident: {}", incidentId);
        return client().get()
                .uri("/incident/{id}", incidentId)
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }

    /**
     * Resume after human-in-the-loop checkpoint.
     */
    public Map<String, Object> resumeAfterReview(String incidentId, boolean approved, String feedback) {
        log.info("Resuming analysis for incident: {} approved={}", incidentId, approved);
        Map<String, Object> payload = Map.of(
                "incident_id", incidentId,
                "approved", approved,
                "feedback", feedback != null ? feedback : ""
        );
        return client().post()
                .uri("/incident/{id}/resume", incidentId)
                .bodyValue(payload)
                .retrieve()
                .bodyToMono(Map.class)
                .block();
    }
}
