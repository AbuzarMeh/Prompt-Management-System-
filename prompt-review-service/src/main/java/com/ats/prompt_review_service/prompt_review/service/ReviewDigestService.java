package com.ats.prompt_review_service.prompt_review.service;

import com.ats.prompt_review_service.prompt_review.dto.response.ReviewDigestResponse;
import com.ats.prompt_review_service.prompt_review.entity.Review;
import com.ats.prompt_review_service.prompt_review.repository.ReviewFileRepository;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import java.util.Map;
import java.util.stream.Collectors;

@Service
public class ReviewDigestService {

    private final ReviewFileRepository reviewRepository;

    private volatile ReviewDigestResponse latestDigest;

    public ReviewDigestService(ReviewFileRepository reviewRepository) {
        this.reviewRepository = reviewRepository;
    }

    public void refreshDigest() {

        List<Review> reviews = reviewRepository.findAll();

        long totalReviews = reviews.size();

        double averageScore = reviews.stream()
                .mapToInt(Review::getScore)
                .average()
                .orElse(0.0);

        UUID highestScoringPromptId = reviews.stream()

            // Group reviews by prompt ID
            .collect(Collectors.groupingBy(Review::getPromptId))

            // Find the prompt with the highest average score
            .entrySet()
            .stream()
            .max(
                    Comparator.comparingDouble(entry ->
                            entry.getValue()
                                    .stream()
                                    .mapToInt(Review::getScore)
                                    .average()
                                    .orElse(0.0)
                    )
            )

            // Return only the prompt ID
            .map(Map.Entry::getKey)

            .orElse(null);

        latestDigest = new ReviewDigestResponse(
                totalReviews,
                averageScore,
                highestScoringPromptId,
                LocalDateTime.now()
        );

        System.out.println("========== REVIEW DIGEST ==========");
        System.out.println("Generated At : " + latestDigest.getGeneratedAt());
        System.out.println("Total Reviews: " + totalReviews);
        System.out.println("Average Score: " + averageScore);
        System.out.println("Highest Rated Prompt: " + highestScoringPromptId);
        System.out.println("==================================");
    }

    public ReviewDigestResponse getLatestDigest() {
        return latestDigest;
    }
}