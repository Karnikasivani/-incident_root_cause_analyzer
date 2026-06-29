package com.rca.report.repository;

import com.rca.report.model.IncidentReport;
import com.rca.report.model.Severity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Repository
public interface IncidentReportRepository extends JpaRepository<IncidentReport, UUID> {
    Optional<IncidentReport> findByIncidentId(UUID incidentId);
    List<IncidentReport> findBySeverityOrderByCreatedAtDesc(Severity severity);
    List<IncidentReport> findAllByOrderByCreatedAtDesc();
}
