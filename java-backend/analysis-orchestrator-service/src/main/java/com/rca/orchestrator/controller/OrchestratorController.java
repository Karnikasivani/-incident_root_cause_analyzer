package com.rca.orchestrator.controller;

import com.rca.orchestrator.dto.AnalyzeRequest;
import com.rca.orchestrator.dto.JobStatusResponse;
import com.rca.orchestrator.dto.ReviewRequest;
import com.rca.orchestrator.service.OrchestratorService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.UUID;

@RestController
@RequestMapping("/api/v1/analysis")
@RequiredArgsConstructor
@Tag(name = "Analysis Orchestrator", description = "Trigger and manage AI-powered RCA analysis")
public class OrchestratorController {

    private final OrchestratorService orchestratorService;

    @PostMapping("/start")
    @Operation(
        summary = "Start incident analysis",
        description = "Triggers the LangGraph multi-agent pipeline for an incident. " +
                      "Runs log analysis → metric correlation → anomaly detection → root cause reasoning. " +
                      "Pauses at human checkpoint if use_hitl=true."
    )
    public ResponseEntity<JobStatusResponse> startAnalysis(@Valid @RequestBody AnalyzeRequest request) {
        return ResponseEntity.ok(orchestratorService.startAnalysis(request));
    }

    @GetMapping("/jobs/{jobId}")
    @Operation(summary = "Get analysis job status and results")
    public ResponseEntity<JobStatusResponse> getJobStatus(@PathVariable UUID jobId) {
        return ResponseEntity.ok(orchestratorService.getJobStatus(jobId));
    }

    @GetMapping("/incidents/{incidentId}/job")
    @Operation(summary = "Get analysis job by incident ID")
    public ResponseEntity<JobStatusResponse> getJobByIncident(@PathVariable UUID incidentId) {
        return ResponseEntity.ok(orchestratorService.getJobByIncidentId(incidentId));
    }

    @PostMapping("/jobs/{jobId}/review")
    @Operation(
        summary = "Submit human review decision",
        description = "Analyst reviews the AI root cause and approves or provides feedback. " +
                      "If approved=false, the RCA agent re-runs with the feedback. " +
                      "If approved=true, the summary writer completes the report."
    )
    public ResponseEntity<JobStatusResponse> submitReview(
            @PathVariable UUID jobId,
            @RequestBody ReviewRequest request) {
        return ResponseEntity.ok(
                orchestratorService.submitReview(jobId, request.isApproved(), request.getFeedback())
        );
    }
}
