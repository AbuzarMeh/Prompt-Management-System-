package com.ats.prompt_service.service.impl;

import java.io.IOException;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;
import java.util.stream.Collectors;

import org.springframework.cache.annotation.CacheEvict;
import org.springframework.cache.annotation.CachePut;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import com.ats.prompt_service.dto.request.CreatePromptRequest;
import com.ats.prompt_service.dto.request.UpdatePromptRequest;
import com.ats.prompt_service.dto.response.PromptPageResponse;
import com.ats.prompt_service.dto.response.PromptResponse;
import com.ats.prompt_service.entity.Prompt;
import com.ats.prompt_service.exception.AttachmentDeleteException;
import com.ats.prompt_service.exception.AttachmentUploadException;
import com.ats.prompt_service.exception.EmptyAttachmentException;
import com.ats.prompt_service.exception.PromptNotFoundException;
import com.ats.prompt_service.exception.UnsupportedAttachmentTypeException;
import com.ats.prompt_service.exception.ValidationException;
import com.ats.prompt_service.repository.PromptRepository;
import com.ats.prompt_service.service.CloudinaryService;
import com.ats.prompt_service.service.PromptService;
import com.ats.prompt_service.exception.AttachmentNotFoundException;

import jakarta.validation.ConstraintViolation;
import jakarta.validation.Validator;

@Service
public class PromptServiceImpl implements PromptService {

    private final PromptRepository promptRepository;
    private final Validator validator;
    private final CloudinaryService cloudinaryService;
    private static final java.util.Set<String> SUPPORTED_ATTACHMENT_TYPES = java.util.Set.of(
            "image/jpeg",
            "image/png",
            "image/gif",
            "image/webp",
            "application/pdf",
            "text/plain",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document" // .docx
    );


    // Constructor Injection
    public PromptServiceImpl(
            PromptRepository promptRepository,
            Validator validator,
            CloudinaryService cloudinaryService) {

        this.promptRepository = promptRepository;
        this.validator = validator;
        this.cloudinaryService = cloudinaryService;
    }

    @Override
    public Prompt createPrompt(CreatePromptRequest request) {
        Prompt prompt = new Prompt();
        prompt.setName(request.getName());
        prompt.setDescription(request.getDescription());
        prompt.setContent(request.getContent());
        prompt.setTags(request.getTags());
        prompt.setModelTarget(request.getModelTarget());

        return promptRepository.save(prompt);
    }

    // @Override
    // public List<Prompt> getAllPrompts() {
    //     return promptRepository.findAll();
    // }
    @Override
    public List<Prompt> getAllPrompts() {

        List<Prompt> prompts = promptRepository.findAll();

        System.out.println("Total prompts = " + prompts.size());

        prompts.forEach(System.out::println);

        return prompts;
    }

    @Override
    public List<Prompt> getPrompts(String tag, Integer limit) {

        List<Prompt> prompts;

        if (tag != null && !tag.isBlank()) {
            prompts = promptRepository.findByTagsContainingIgnoreCase(tag);
        } else {
            prompts = getAllPrompts();   // Reuse the existing method
        }

        if (limit != null && limit > 0 && limit < prompts.size()) {
            prompts = prompts.subList(0, limit);
        }

        return prompts;
    }

    @Override
    @Cacheable(value = "prompts", key = "#id")
    public Prompt getPromptById(UUID id) {

        System.out.println("Fetching prompt from DATABASE: " + id);

        return promptRepository.findById(id)
                .orElseThrow(() ->
                        new PromptNotFoundException(
                                "Prompt not found with id: " + id
                        ));
    }

    @Override
    @CachePut(value = "prompts", key = "#id")
    public Prompt updatePrompt(UUID id, UpdatePromptRequest request) {

        Prompt existingPrompt = promptRepository.findById(id)
                .orElseThrow(() ->
                        new PromptNotFoundException(
                                "Prompt not found with id: " + id
                        ));

        existingPrompt.setName(request.getName());
        existingPrompt.setDescription(request.getDescription());
        existingPrompt.setContent(request.getContent());
        existingPrompt.setTags(request.getTags());
        existingPrompt.setModelTarget(request.getModelTarget());

        return promptRepository.save(existingPrompt);
    }

    @Override
    @CacheEvict(value = "prompts", key = "#id")
    public void deletePrompt(UUID id) {

        if (!promptRepository.existsById(id)) {
            throw new PromptNotFoundException(
                    "Prompt not found with id: " + id
            );
        }

        promptRepository.deleteById(id);
    }

    @Override
    public boolean promptExists(UUID id) {
        return promptRepository.existsById(id);
    }

    @Override
    @CachePut(value = "prompts", key = "#id")
    public Prompt patchPrompt(UUID id, Map<String, Object> updates) {

        Prompt prompt = promptRepository.findById(id)
                .orElseThrow(() ->
                        new PromptNotFoundException("Prompt not found with id: " + id));

        applyStringUpdate(updates, "name", prompt::setName);
        applyStringUpdate(updates, "description", prompt::setDescription);
        applyStringUpdate(updates, "content", prompt::setContent);
        applyStringUpdate(updates, "tags", prompt::setTags);
        applyStringUpdate(updates, "modelTarget", prompt::setModelTarget);

        var violations = validator.validate(prompt);

        if (!violations.isEmpty()) {
            Map<String, String> errors = new java.util.HashMap<>();

            for (ConstraintViolation<Prompt> violation : violations) {
                errors.put(
                        violation.getPropertyPath().toString(),
                        violation.getMessage()
                );
            }

            throw new ValidationException(errors);
        }

        return promptRepository.save(prompt);
    }

    private void applyStringUpdate(
            Map<String, Object> updates,
            String field,
            Consumer<String> setter) {

        if (!updates.containsKey(field)) {
            return;
        }

        Object value = updates.get(field);

        if (value != null && !(value instanceof String)) {
            throw new ValidationException(
                    Map.of(field, field + " must be a string")
            );
        }

        setter.accept((String) value);
    }

    @Override
    @CachePut(value = "prompts", key = "#id")
    public Prompt uploadAttachment(UUID id, MultipartFile file) {

        if (file == null || file.isEmpty()) {
            throw new EmptyAttachmentException(
                    "Attachment file cannot be empty."
            );
        }

        String contentType = file.getContentType();
        if (contentType == null || !SUPPORTED_ATTACHMENT_TYPES.contains(contentType)) {
            throw new UnsupportedAttachmentTypeException(
                    "Unsupported attachment type: " + contentType
            );
        }

        Prompt prompt = promptRepository.findById(id)
                .orElseThrow(() ->
                        new PromptNotFoundException(
                                "Prompt not found with id: " + id
                        ));

        try {
            Map<?, ?> uploadResult = cloudinaryService.uploadFile(file);

            prompt.setAttachmentUrl(
                    (String) uploadResult.get("secure_url")
            );

            prompt.setAttachmentPublicId(
                    (String) uploadResult.get("public_id")
            );

            return promptRepository.save(prompt);

        } catch (IOException ex) {
            throw new AttachmentUploadException(
                    "Failed to upload attachment.",
                    ex
            );
        }
    }
    
    @Override
    @CachePut(value = "prompts", key = "#id")
    public Prompt deleteAttachment(UUID id) {

        Prompt prompt = promptRepository.findById(id)
                .orElseThrow(() ->
                        new PromptNotFoundException(
                                "Prompt not found with id: " + id
                        ));

        if (prompt.getAttachmentPublicId() == null || prompt.getAttachmentPublicId().isBlank()) {
            throw new AttachmentNotFoundException("Prompt does not have an attachment.");
        }

        try {

            cloudinaryService.deleteFile(
                    prompt.getAttachmentPublicId()
            );

            prompt.setAttachmentUrl(null);
            prompt.setAttachmentPublicId(null);

            return promptRepository.save(prompt);

        } catch (IOException ex) {

            throw new AttachmentDeleteException(
                    "Failed to delete attachment.",
                    ex
            );

        }
    }

    @Override
    public PromptPageResponse getPromptsPaginated(
            String tag, int page, int size, String sortBy, String direction) {

        // Translate the plain-text direction param into Spring's typed enum.
        Sort.Direction sortDirection = "desc".equalsIgnoreCase(direction)
                ? Sort.Direction.DESC
                : Sort.Direction.ASC;

        Sort sort = Sort.by(sortDirection, sortBy);
        Pageable pageable = PageRequest.of(page, size, sort);

        Page<Prompt> promptPage = (tag != null && !tag.isBlank())
                ? promptRepository.findByTagsContainingIgnoreCase(tag, pageable)
                : promptRepository.findAll(pageable);

        List<PromptResponse> content = promptPage.getContent().stream()
                .map(p -> PromptResponse.builder()
                        .id(p.getId())
                        .name(p.getName())
                        .description(p.getDescription())
                        .content(p.getContent())
                        .tags(p.getTags())
                        .modelTarget(p.getModelTarget())
                        .attachmentUrl(p.getAttachmentUrl())
                        .attachmentPublicId(p.getAttachmentPublicId())
                        .createdAt(p.getCreatedAt())
                        .updatedAt(p.getUpdatedAt())
                        .build())
                .collect(Collectors.toList());

        return PromptPageResponse.builder()
                .content(content)
                .totalElements(promptPage.getTotalElements())
                .totalPages(promptPage.getTotalPages())
                .currentPage(promptPage.getNumber())
                .pageSize(promptPage.getSize())
                .build();
    }
}
