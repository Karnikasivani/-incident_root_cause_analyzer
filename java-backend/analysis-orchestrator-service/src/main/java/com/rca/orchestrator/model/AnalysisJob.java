package com.rca.orchestrator.model;

import jakarta.persistence.*;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "analysis_jobs")
@Data
@NoArgsConstructor
public class AnalysisJob {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "incident_id", nullable = false)
    private UUID incidentId;

    @Enumerated(EnumType.STRING)
    private JobStatus status;

    @Column(name = "ai_session_id")
    private String aiSessionId;   // maps to LangGraph thread_id

    @Column(name = "root_cause", columnDefinition = "TEXT")
    private String rootCause;

    @Column(name = "incident_summary", columnDefinition = "TEXT")
    private String incidentSummary;

    @Column(name = "recommended_actions", columnDefinition = "TEXT")
    private String recommendedActions;  // JSON array

    @Column(name = "log_analysis", columnDefinition = "TEXT")
    private String logAnalysis;

    @Column(name = "metric_analysis", columnDefinition = "TEXT")
    private String metricAnalysis;

    @Column(name = "anomaly_findings", columnDefinition = "TEXT")
    private String anomalyFindings;

    @Column(name = "human_approved")
    private Boolean humanApproved;

    @Column(name = "created_at")
    private Instant createdAt;

    @Column(name = "completed_at")
    private Instant completedAt;

    @PrePersist
    protected void onCreate() {
        createdAt = Instant.now();
        if (status == null) status = JobStatus.PENDING;
    }
}
