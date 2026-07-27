package com.ats.prompt_review_service.prompt_review.dto.response;

import java.time.LocalDateTime;
import java.util.UUID;

public class ReviewDigestResponse {

    private long totalReviews;
    private double averageScore;
    private UUID highestScoringPromptId;
    private LocalDateTime generatedAt;

    public ReviewDigestResponse() {
    }

    public ReviewDigestResponse(
            long totalReviews,
            double averageScore,
            UUID highestScoringPromptId,
            LocalDateTime generatedAt) {

        this.totalReviews = totalReviews;
        this.averageScore = averageScore;
        this.highestScoringPromptId = highestScoringPromptId;
        this.generatedAt = generatedAt;
    }

    public long getTotalReviews() {
        return totalReviews;
    }

    public void setTotalReviews(long totalReviews) {
        this.totalReviews = totalReviews;
    }

    public double getAverageScore() {
        return averageScore;
    }

    public void setAverageScore(double averageScore) {
        this.averageScore = averageScore;
    }

    public UUID getHighestScoringPromptId() {
        return highestScoringPromptId;
    }

    public void setHighestScoringPromptId(UUID highestScoringPromptId) {
        this.highestScoringPromptId = highestScoringPromptId;
    }

    public LocalDateTime getGeneratedAt() {
        return generatedAt;
    }

    public void setGeneratedAt(LocalDateTime generatedAt) {
        this.generatedAt = generatedAt;
    }
}