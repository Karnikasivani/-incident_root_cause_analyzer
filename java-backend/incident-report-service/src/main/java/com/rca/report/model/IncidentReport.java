package com.rca.report.model;

import jakarta.persistence.*;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "incident_reports")
@Data
@NoArgsConstructor
public class IncidentReport {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "incident_id", nullable = false, unique = true)
    private UUID incidentId;

    @Column(nullable = false)
    private String title;

    @Enumerated(EnumType.STRING)
    private Severity severity;

    @Column(name = "root_cause", columnDefinition = "TEXT")
    private String rootCause;

    @Column(name = "summary", columnDefinition = "TEXT")
    private String summary;

    @Column(name = "causal_chain", columnDefinition = "TEXT")
    private String causalChain;          // JSON array

    @Column(name = "affected_services", columnDefinition = "TEXT")
    private String affectedServices;     // JSON array

    @Column(name = "recommended_actions", columnDefinition = "TEXT")
    private String recommendedActions;   // JSON array

    @Column(name = "prevention_steps", columnDefinition = "TEXT")
    private String preventionSteps;      // JSON array

    @Column(name = "log_analysis", columnDefinition = "TEXT")
    private String logAnalysis;

    @Column(name = "metric_analysis", columnDefinition = "TEXT")
    private String metricAnalysis;

    @Column(name = "anomaly_findings", columnDefinition = "TEXT")
    private String anomalyFindings;

    @Column(name = "created_at")
    private Instant createdAt;

    @Column(name = "analyst_approved_by")
    private String analystApprovedBy;

    @PrePersist
    protected void onCreate() {
        createdAt = Instant.now();
    }
}
