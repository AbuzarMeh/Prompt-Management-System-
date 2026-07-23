package com.ats.prompt_service.exception;

public class AttachmentUploadException extends RuntimeException {

    public AttachmentUploadException(String message) {
        super(message);
    }

    public AttachmentUploadException(String message, Throwable cause) {
        super(message, cause);
    }
}