package com.ats.prompt_review_service.prompt_review.service.impl;

import com.ats.prompt_review_service.prompt_review.client.PromptServiceClient;
import com.ats.prompt_review_service.prompt_review.dto.request.CreateReviewRequest;
import com.ats.prompt_review_service.prompt_review.dto.response.PromptResponse;
import com.ats.prompt_review_service.prompt_review.dto.response.ReviewSummaryResponse;
import com.ats.prompt_review_service.prompt_review.entity.Review;
import com.ats.prompt_review_service.prompt_review.exception.ReviewNotFoundException;
import com.ats.prompt_review_service.prompt_review.repository.ReviewFileRepository;
import com.ats.prompt_review_service.prompt_review.service.NotificationService;
import com.ats.prompt_review_service.prompt_review.dto.response.ReviewPageResponse;
import java.util.ArrayList;
import java.util.Comparator;

import com.ats.prompt_review_service.prompt_review.service.ReviewService;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.UUID;
import java.util.stream.Collectors;

@Service
public class ReviewServiceImpl implements ReviewService {

    private final ReviewFileRepository reviewRepository;
    private final PromptServiceClient promptServiceClient;
    private final NotificationService notificationService;
    
    public ReviewServiceImpl(
        ReviewFileRepository reviewRepository,
        PromptServiceClient promptServiceClient,
        NotificationService notificationService) {

    this.reviewRepository = reviewRepository;
    this.promptServiceClient = promptServiceClient;
    this.notificationService = notificationService;
}

    @Override
        public Review createReview(CreateReviewRequest request) {

        PromptResponse prompt =
                promptServiceClient.getPrompt(request.getPromptId());

        Review review = new Review();

        review.initialize();

        review.setPromptId(request.getPromptId());
        review.setPromptSnapshot(prompt.getContent());
        review.setReviewerName(request.getReviewerName());
        review.setScore(request.getScore());
        review.setFeedback(request.getFeedback());

        Review savedReview = reviewRepository.save(review);

        notificationService.sendReviewNotification(savedReview);

        return savedReview;
    }

    @Override
        public List<Review> getAllReviews(UUID promptId) {

        if (promptId == null) {
            return reviewRepository.findAll();
        }

        return reviewRepository.findByPromptId(promptId);
    }

    @Override
        public Review getReviewById(UUID id) {

        return reviewRepository.findById(id)
                .orElseThrow(() ->
                        new ReviewNotFoundException(
                                "Review not found with id: " + id
                        ));
    }

    @Override
        public ReviewSummaryResponse getReviewSummary(UUID promptId) {

        List<Review> reviews =
                reviewRepository.findByPromptId(promptId);

        ReviewSummaryResponse summary =
                new ReviewSummaryResponse();

        summary.setPromptId(promptId);

        summary.setTotalReviews(reviews.size());

        double average =
                reviews.stream()
                        .mapToInt(Review::getScore)
                        .average()
                        .orElse(0);

        summary.setAverageScore(average);

        summary.setFeedback(
                reviews.stream()
                        .map(Review::getFeedback)
                        .collect(Collectors.toList())
        );

        return summary;
    }

        @Override
        public ReviewPageResponse getReviewsPaginated(
                UUID promptId, int page, int size, String sortBy, String direction) {

        // Same filtering your existing getAllReviews already does.
        List<Review> reviews = (promptId == null)
                ? reviewRepository.findAll()
                : reviewRepository.findByPromptId(promptId);

        // No JPA here, so we build the Comparator by hand instead of
        // letting Spring Data translate a string into SQL ORDER BY.
        Comparator<Review> comparator = switch (sortBy) {
                case "score" -> Comparator.comparing(Review::getScore);
                case "reviewerName" -> Comparator.comparing(Review::getReviewerName);
                case "reviewedAt" -> Comparator.comparing(Review::getReviewedAt);
                default -> throw new IllegalArgumentException(
                        "Invalid sortBy field: " + sortBy);
        };

        if ("desc".equalsIgnoreCase(direction)) {
                comparator = comparator.reversed();
        }

        List<Review> sorted = new ArrayList<>(reviews);
        sorted.sort(comparator);

        int totalElements = sorted.size();
        int totalPages = (int) Math.ceil((double) totalElements / size);

        int fromIndex = page * size;
        int toIndex = Math.min(fromIndex + size, totalElements);

        // page is past the end -> empty page, not an exception
        List<Review> pageContent = (fromIndex >= totalElements)
                ? new ArrayList<>()
                : sorted.subList(fromIndex, toIndex);

        return ReviewPageResponse.builder()
                .content(pageContent)
                .totalElements(totalElements)
                .totalPages(totalPages)
                .currentPage(page)
                .pageSize(size)
                .build();
        }

}