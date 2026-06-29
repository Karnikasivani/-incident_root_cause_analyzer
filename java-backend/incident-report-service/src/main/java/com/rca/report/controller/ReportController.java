package com.rca.report.controller;

import com.rca.report.dto.CreateReportRequest;
import com.rca.report.model.IncidentReport;
import com.rca.report.service.ReportService;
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
@RequestMapping("/api/v1/reports")
@RequiredArgsConstructor
@Tag(name = "Incident Reports", description = "Store and retrieve finalized RCA reports")
public class ReportController {

    private final ReportService reportService;

    @PostMapping
    @Operation(summary = "Create a finalized incident report",
               description = "Called by orchestrator after AI analysis completes and analyst approves.")
    public ResponseEntity<IncidentReport> createReport(@Valid @RequestBody CreateReportRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(reportService.createReport(request));
    }

    @GetMapping("/{reportId}")
    @Operation(summary = "Get report by ID")
    public ResponseEntity<IncidentReport> getReport(@PathVariable UUID reportId) {
        return ResponseEntity.ok(reportService.getReport(reportId));
    }

    @GetMapping("/incident/{incidentId}")
    @Operation(summary = "Get report by incident ID")
    public ResponseEntity<IncidentReport> getReportByIncident(@PathVariable UUID incidentId) {
        return ResponseEntity.ok(reportService.getReportByIncident(incidentId));
    }

    @GetMapping
    @Operation(summary = "List all incident reports")
    public ResponseEntity<List<IncidentReport>> getAllReports() {
        return ResponseEntity.ok(reportService.getAllReports());
    }

    @GetMapping(params = "severity")
    @Operation(summary = "Filter reports by severity")
    public ResponseEntity<List<IncidentReport>> getReportsBySeverity(@RequestParam String severity) {
        return ResponseEntity.ok(reportService.getReportsBySeverity(severity));
    }

    @GetMapping("/{reportId}/actions")
    @Operation(summary = "Get recommended actions for a report")
    public ResponseEntity<List<String>> getRecommendedActions(@PathVariable UUID reportId) {
        return ResponseEntity.ok(reportService.getRecommendedActions(reportId));
    }
}
