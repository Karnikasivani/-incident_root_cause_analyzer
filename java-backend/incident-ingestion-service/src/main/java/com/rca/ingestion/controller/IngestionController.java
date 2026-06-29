package com.rca.ingestion.controller;

import com.rca.ingestion.dto.IngestionRequest;
import com.rca.ingestion.dto.IngestionResponse;
import com.rca.ingestion.model.Incident;
import com.rca.ingestion.service.IngestionService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/incidents")
@RequiredArgsConstructor
@Tag(name = "Incident Ingestion", description = "Receive and store raw incident data")
public class IngestionController {

    private final IngestionService ingestionService;

    @PostMapping
    @Operation(summary = "Ingest a new incident", description = "Accepts logs, metrics, and alerts for a new production incident")
    public ResponseEntity<IngestionResponse> ingestIncident(
            @Valid @RequestBody IngestionRequest request) {
        IngestionResponse response = ingestionService.ingestIncident(request);
        return ResponseEntity.status(HttpStatus.CREATED).body(response);
    }

    @GetMapping("/{incidentId}")
    @Operation(summary = "Get incident by ID")
    public ResponseEntity<Incident> getIncident(@PathVariable UUID incidentId) {
        return ResponseEntity.ok(ingestionService.getIncident(incidentId));
    }

    @GetMapping
    @Operation(summary = "List all incidents")
    public ResponseEntity<List<Incident>> getAllIncidents() {
        return ResponseEntity.ok(ingestionService.getAllIncidents());
    }
}
