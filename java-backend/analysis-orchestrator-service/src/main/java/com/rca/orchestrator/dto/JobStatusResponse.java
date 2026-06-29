package com.rca.orchestrator.dto;

import com.rca.orchestrator.model.JobStatus;
import lombok.AllArgsConstructor;
import lombok.Data;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

@Data
@AllArgsConstructor
public class JobStatusResponse {
    private UUID jobId;
    private UUID incidentId;
    private JobStatus status;
    private String rootCause;
    private String incidentSummary;
    private List<String> recommendedActions;
    private String logAnalysis;
    private String metricAnalysis;
    private String anomalyFindings;
    private Boolean humanApproved;
    private Instant createdAt;
    private Instant completedAt;
}
