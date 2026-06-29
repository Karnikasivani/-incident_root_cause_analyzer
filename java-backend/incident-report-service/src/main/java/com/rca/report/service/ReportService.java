package com.rca.report.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.rca.report.dto.CreateReportRequest;
import com.rca.report.model.IncidentReport;
import com.rca.report.model.Severity;
import com.rca.report.repository.IncidentReportRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Collections;
import java.util.List;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
public class ReportService {

    private final IncidentReportRepository reportRepository;
    private final ObjectMapper objectMapper;

    @Transactional
    public IncidentReport createReport(CreateReportRequest request) {
        reportRepository.findByIncidentId(request.getIncidentId()).ifPresent(existing -> {
            throw new RuntimeException("Report already exists for incident: " + request.getIncidentId());
        });

        IncidentReport report = new IncidentReport();
        report.setIncidentId(request.getIncidentId());
        report.setTitle(request.getTitle());
        report.setRootCause(request.getRootCause());
        report.setSummary(request.getSummary());
        report.setLogAnalysis(request.getLogAnalysis());
        report.setMetricAnalysis(request.getMetricAnalysis());
        report.setAnomalyFindings(request.getAnomalyFindings());
        report.setAnalystApprovedBy(request.getAnalystApprovedBy());

        try {
            report.setSeverity(Severity.valueOf(
                    request.getSeverity() != null ? request.getSeverity().toUpperCase() : "HIGH"
            ));
        } catch (IllegalArgumentException e) {
            report.setSeverity(Severity.HIGH);
        }

        report.setCausalChain(toJson(request.getCausalChain()));
        report.setAffectedServices(toJson(request.getAffectedServices()));
        report.setRecommendedActions(toJson(request.getRecommendedActions()));
        report.setPreventionSteps(toJson(request.getPreventionSteps()));

        IncidentReport saved = reportRepository.save(report);
        log.info("Incident report created: {} for incident {}", saved.getId(), saved.getIncidentId());
        return saved;
    }

    public IncidentReport getReport(UUID reportId) {
        return reportRepository.findById(reportId)
                .orElseThrow(() -> new RuntimeException("Report not found: " + reportId));
    }

    public IncidentReport getReportByIncident(UUID incidentId) {
        return reportRepository.findByIncidentId(incidentId)
                .orElseThrow(() -> new RuntimeException("No report for incident: " + incidentId));
    }

    public List<IncidentReport> getAllReports() {
        return reportRepository.findAllByOrderByCreatedAtDesc();
    }

    public List<IncidentReport> getReportsBySeverity(String severity) {
        return reportRepository.findBySeverityOrderByCreatedAtDesc(Severity.valueOf(severity.toUpperCase()));
    }

    public List<String> getRecommendedActions(UUID reportId) {
        IncidentReport report = getReport(reportId);
        return fromJson(report.getRecommendedActions());
    }

    private String toJson(List<String> list) {
        if (list == null) return "[]";
        try {
            return objectMapper.writeValueAsString(list);
        } catch (JsonProcessingException e) {
            return "[]";
        }
    }

    private List<String> fromJson(String json) {
        if (json == null) return Collections.emptyList();
        try {
            return objectMapper.readValue(json, new TypeReference<List<String>>() {});
        } catch (Exception e) {
            return Collections.emptyList();
        }
    }
}
