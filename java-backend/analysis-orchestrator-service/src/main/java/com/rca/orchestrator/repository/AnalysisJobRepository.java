package com.rca.orchestrator.repository;

import com.rca.orchestrator.model.AnalysisJob;
import com.rca.orchestrator.model.JobStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Repository
public interface AnalysisJobRepository extends JpaRepository<AnalysisJob, UUID> {
    Optional<AnalysisJob> findByIncidentId(UUID incidentId);
    List<AnalysisJob> findByStatus(JobStatus status);
}
