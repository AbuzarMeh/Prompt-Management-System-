package com.ats.prompt_service.repository;

import com.ats.prompt_service.entity.Prompt;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;

import java.util.List;
import java.util.UUID;

public interface PromptRepository extends JpaRepository<Prompt, UUID> {

    List<Prompt> findByTagsContainingIgnoreCase(String tag);
    // Overload: same query, but Pageable in -> Page out.
    // Spring Data derives the SQL from the method name; passing Pageable
    // makes it add LIMIT/OFFSET/ORDER BY and run a COUNT query for totals.
    Page<Prompt> findByTagsContainingIgnoreCase(String tag, Pageable pageable);
}