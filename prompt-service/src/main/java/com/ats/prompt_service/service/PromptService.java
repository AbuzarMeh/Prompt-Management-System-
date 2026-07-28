package com.ats.prompt_service.service;

import com.ats.prompt_service.dto.request.CreatePromptRequest;
import com.ats.prompt_service.dto.request.UpdatePromptRequest;
import com.ats.prompt_service.entity.Prompt;
import com.ats.prompt_service.dto.response.PromptPageResponse;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;
import java.util.Map;
import java.util.UUID;

public interface PromptService {

    Prompt createPrompt(CreatePromptRequest request);

    List<Prompt> getAllPrompts();

    List<Prompt> getPrompts(String tag, Integer limit);

    Prompt getPromptById(UUID id);

    Prompt updatePrompt(UUID id, UpdatePromptRequest request);

    void deletePrompt(UUID id);

    boolean promptExists(UUID id);

    Prompt patchPrompt(UUID id, Map<String, Object> updates);

    Prompt uploadAttachment(UUID id, MultipartFile file);

    Prompt deleteAttachment(UUID id);
    
    PromptPageResponse getPromptsPaginated(String tag, int page, int size, String sortBy, String direction);
}