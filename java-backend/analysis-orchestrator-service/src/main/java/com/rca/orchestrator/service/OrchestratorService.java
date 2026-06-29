package com.rca.orchestrator.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.rca.orchestrator.client.AiEngineClient;
import com.rca.orchestrator.dto.AnalyzeRequest;
import com.rca.orchestrator.dto.JobStatusResponse;
import com.rca.orchestrator.model.AnalysisJob;
import com.rca.orchestrator.model.JobStatus;
import com.rca.orchestrator.repository.AnalysisJobRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
public class OrchestratorService {

    private final AnalysisJobRepository jobRepository;
    private final AiEngineClient aiEngineClient;
    private final ObjectMapper objectMapper;

    @Transactional
    public JobStatusResponse startAnalysis(AnalyzeRequest request) {
        AnalysisJob job = new AnalysisJob();
        job.setIncidentId(request.getIncidentId());
        job.setStatus(JobStatus.RUNNING);
        job.setAiSessionId(request.getIncidentId().toString());
        job = jobRepository.save(job);

        try {
            Map<String, Object> aiResponse = aiEngineClient.startAnalysis(
                    request.getIncidentId().toString(),
                    request.getDescription(),
                    request.isUseHitl()
            );
            updateJobFromAiResponse(job, aiResponse);
        } catch (Exception e) {
            log.error("AI engine call failed for incident {}: {}", request.getIncidentId(), e.getMessage());
            job.setStatus(JobStatus.FAILED);
        }

        jobRepository.save(job);
        return toResponse(job);
    }

    public JobStatusResponse getJobStatus(UUID jobId) {
        AnalysisJob job = jobRepository.findById(jobId)
                .orElseThrow(() -> new RuntimeException("Analysis job not found: " + jobId));
        return toResponse(job);
    }

    public JobStatusResponse getJobByIncidentId(UUID incidentId) {
        AnalysisJob job = jobRepository.findByIncidentId(incidentId)
                .orElseThrow(() -> new RuntimeException("No analysis job for incident: " + incidentId));
        return toResponse(job);
    }

    @Transactional
    public JobStatusResponse submitReview(UUID jobId, boolean approved, String feedback) {
        AnalysisJob job = jobRepository.findById(jobId)
                .orElseThrow(() -> new RuntimeException("Analysis job not found: " + jobId));

        job.setHumanApproved(approved);

        try {
            Map<String, Object> aiResponse = aiEngineClient.resumeAfterReview(
                    job.getAiSessionId(), approved, feedback
            );
            updateJobFromAiResponse(job, aiResponse);
        } catch (Exception e) {
            log.error("Failed to resume AI engine for job {}: {}", jobId, e.getMessage());
            job.setStatus(JobStatus.FAILED);
        }

        jobRepository.save(job);
        return toResponse(job);
    }

    private void updateJobFromAiResponse(AnalysisJob job, Map<String, Object> response) {
        String aiStatus = (String) response.getOrDefault("status", "running");

        switch (aiStatus) {
            case "completed" -> {
                job.setStatus(JobStatus.COMPLETED);
                job.setCompletedAt(Instant.now());
            }
            case "awaiting_approval" -> job.setStatus(JobStatus.AWAITING_APPROVAL);
            default -> job.setStatus(JobStatus.RUNNING);
        }

        job.setRootCause((String) response.get("root_cause"));
        job.setIncidentSummary((String) response.get("incident_summary"));
        job.setLogAnalysis((String) response.get("log_analysis"));
        job.setMetricAnalysis((String) response.get("metric_analysis"));
        job.setAnomalyFindings((String) response.get("anomaly_findings"));

        Object actions = response.get("recommended_actions");
        if (actions instanceof List<?> list) {
            try {
                job.setRecommendedActions(objectMapper.writeValueAsString(list));
            } catch (Exception e) {
                log.warn("Could not serialize recommended_actions");
            }
        }
    }

    private JobStatusResponse toResponse(AnalysisJob job) {
        List<String> actions = Collections.emptyList();
        if (job.getRecommendedActions() != null) {
            try {
                actions = objectMapper.readValue(job.getRecommendedActions(),
                        new TypeReference<List<String>>() {});
            } catch (Exception ignored) {}
        }
        return new JobStatusResponse(
                job.getId(),
                job.getIncidentId(),
                job.getStatus(),
                job.getRootCause(),
                job.getIncidentSummary(),
                actions,
                job.getLogAnalysis(),
                job.getMetricAnalysis(),
                job.getAnomalyFindings(),
                job.getHumanApproved(),
                job.getCreatedAt(),
                job.getCompletedAt()
        );
    }
}
