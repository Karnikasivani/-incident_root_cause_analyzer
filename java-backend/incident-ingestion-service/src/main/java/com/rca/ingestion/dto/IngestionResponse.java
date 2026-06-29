package com.rca.ingestion.dto;

import com.rca.ingestion.model.IncidentStatus;
import lombok.AllArgsConstructor;
import lombok.Data;

import java.time.Instant;
import java.util.UUID;

@Data
@AllArgsConstructor
public class IngestionResponse {
    private UUID incidentId;
    private String title;
    private IncidentStatus status;
    private Instant createdAt;
    private String message;
}
