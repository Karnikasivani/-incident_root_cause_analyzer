package com.rca.ingestion.service;

import com.rca.ingestion.dto.IngestionRequest;
import com.rca.ingestion.dto.IngestionResponse;
import com.rca.ingestion.model.Incident;
import com.rca.ingestion.model.IncidentStatus;
import com.rca.ingestion.repository.IncidentRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
public class IngestionService {

    private final IncidentRepository incidentRepository;

    @Transactional
    public IngestionResponse ingestIncident(IngestionRequest request) {
        log.info("Ingesting new incident: {}", request.getTitle());

        Incident incident = new Incident();
        incident.setTitle(request.getTitle());
        incident.setDescription(request.getDescription());
        incident.setRawLogs(request.getRawLogs());
        incident.setRawMetrics(request.getRawMetrics());
        incident.setRawAlerts(request.getRawAlerts());
        incident.setStatus(IncidentStatus.RECEIVED);

        Incident saved = incidentRepository.save(incident);
        log.info("Incident saved with ID: {}", saved.getId());

        return new IngestionResponse(
                saved.getId(),
                saved.getTitle(),
                saved.getStatus(),
                saved.getCreatedAt(),
                "Incident received. Submit to /analyze to start RCA."
        );
    }

    public Incident getIncident(UUID incidentId) {
        return incidentRepository.findById(incidentId)
                .orElseThrow(() -> new RuntimeException("Incident not found: " + incidentId));
    }

    public List<Incident> getAllIncidents() {
        return incidentRepository.findAllByOrderByCreatedAtDesc();
    }

    @Transactional
    public void updateStatus(UUID incidentId, IncidentStatus status) {
        Incident incident = getIncident(incidentId);
        incident.setStatus(status);
        incidentRepository.save(incident);
        log.info("Incident {} status updated to {}", incidentId, status);
    }
}
