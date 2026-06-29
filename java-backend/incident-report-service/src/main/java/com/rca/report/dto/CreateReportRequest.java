package com.rca.report.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.util.List;
import java.util.UUID;

@Data
public class CreateReportRequest {

    @NotNull
    private UUID incidentId;

    @NotBlank
    private String title;

    private String severity;
    private String rootCause;
    private String summary;
    private List<String> causalChain;
    private List<String> affectedServices;
    private List<String> recommendedActions;
    private List<String> preventionSteps;
    private String logAnalysis;
    private String metricAnalysis;
    private String anomalyFindings;
    private String analystApprovedBy;
}
