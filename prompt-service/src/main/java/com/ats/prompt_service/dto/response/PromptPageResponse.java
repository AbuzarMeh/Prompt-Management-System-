package com.ats.prompt_service.dto.response;

import java.util.List;

public class PromptPageResponse {

    private List<PromptResponse> content;
    private long totalElements;
    private int totalPages;
    private int currentPage;
    private int pageSize;

    public PromptPageResponse() {
    }

    public PromptPageResponse(List<PromptResponse> content, long totalElements,
                               int totalPages, int currentPage, int pageSize) {
        this.content = content;
        this.totalElements = totalElements;
        this.totalPages = totalPages;
        this.currentPage = currentPage;
        this.pageSize = pageSize;
    }

    public List<PromptResponse> getContent() { return content; }
    public void setContent(List<PromptResponse> content) { this.content = content; }

    public long getTotalElements() { return totalElements; }
    public void setTotalElements(long totalElements) { this.totalElements = totalElements; }

    public int getTotalPages() { return totalPages; }
    public void setTotalPages(int totalPages) { this.totalPages = totalPages; }

    public int getCurrentPage() { return currentPage; }
    public void setCurrentPage(int currentPage) { this.currentPage = currentPage; }

    public int getPageSize() { return pageSize; }
    public void setPageSize(int pageSize) { this.pageSize = pageSize; }

    public static Builder builder() { return new Builder(); }

    public static class Builder {
        private List<PromptResponse> content;
        private long totalElements;
        private int totalPages;
        private int currentPage;
        private int pageSize;

        public Builder content(List<PromptResponse> content) { this.content = content; return this; }
        public Builder totalElements(long totalElements) { this.totalElements = totalElements; return this; }
        public Builder totalPages(int totalPages) { this.totalPages = totalPages; return this; }
        public Builder currentPage(int currentPage) { this.currentPage = currentPage; return this; }
        public Builder pageSize(int pageSize) { this.pageSize = pageSize; return this; }

        public PromptPageResponse build() {
            return new PromptPageResponse(content, totalElements, totalPages, currentPage, pageSize);
        }
    }
}