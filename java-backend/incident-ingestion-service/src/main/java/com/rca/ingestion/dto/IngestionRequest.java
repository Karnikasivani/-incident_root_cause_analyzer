package com.rca.ingestion.dto;

import jakarta.validation.constraints.NotBlank;
import lombok.Data;

@Data
public class IngestionRequest {

    @NotBlank(message = "Incident title is required")
    private String title;

    @NotBlank(message = "Incident description is required")
    private String description;

    // JSON arrays as strings — caller sends raw log/metric/alert payloads
    private String rawLogs;
    private String rawMetrics;
    private String rawAlerts;
}
