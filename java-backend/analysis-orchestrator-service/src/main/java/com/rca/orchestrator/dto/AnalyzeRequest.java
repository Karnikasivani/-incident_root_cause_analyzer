package com.rca.orchestrator.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.util.UUID;

@Data
public class AnalyzeRequest {

    @NotNull(message = "incidentId is required")
    private UUID incidentId;

    @NotBlank(message = "description is required")
    private String description;

    private boolean useHitl = true;
}
