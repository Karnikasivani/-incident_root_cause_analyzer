package com.rca.ingestion.repository;

import com.rca.ingestion.model.Incident;
import com.rca.ingestion.model.IncidentStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.UUID;

@Repository
public interface IncidentRepository extends JpaRepository<Incident, UUID> {
    List<Incident> findByStatus(IncidentStatus status);
    List<Incident> findAllByOrderByCreatedAtDesc();
}
