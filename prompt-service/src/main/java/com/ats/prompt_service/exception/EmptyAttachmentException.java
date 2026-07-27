package com.ats.prompt_service.exception;

public class EmptyAttachmentException extends RuntimeException {

    public EmptyAttachmentException(String message) {
        super(message);
    }
}