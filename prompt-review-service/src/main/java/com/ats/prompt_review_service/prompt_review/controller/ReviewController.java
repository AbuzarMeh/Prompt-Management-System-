package com.ats.prompt_review_service.prompt_review.controller;

import com.ats.prompt_review_service.prompt_review.dto.request.CreateReviewRequest;
import com.ats.prompt_review_service.prompt_review.dto.response.ReviewSummaryResponse;
import com.ats.prompt_review_service.prompt_review.entity.Review;
import com.ats.prompt_review_service.prompt_review.service.ReviewService;
import com.ats.prompt_review_service.prompt_review.service.ReviewDigestService;
import com.ats.prompt_review_service.prompt_review.dto.response.ReviewDigestResponse;
import com.ats.prompt_review_service.prompt_review.dto.response.ReviewPageResponse;

import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/reviews")
public class ReviewController {

    private final ReviewService reviewService;
    private final ReviewDigestService reviewDigestService;


    public ReviewController(
            ReviewService reviewService,
            ReviewDigestService reviewDigestService) {

        this.reviewService = reviewService;
        this.reviewDigestService = reviewDigestService;
    }

    @PostMapping
    public ResponseEntity<Review> createReview(
            @Valid @RequestBody CreateReviewRequest request) {

        Review review = reviewService.createReview(request);

        return ResponseEntity.status(HttpStatus.CREATED).body(review);
    }

    @GetMapping
    public ResponseEntity<ReviewPageResponse> getReviews(
            @RequestParam(required = false) UUID promptId,
            @RequestParam(required = false) Integer page,
            @RequestParam(required = false) Integer size,
            @RequestParam(required = false) String sortBy,
            @RequestParam(required = false) String direction) {

        int pageNum = (page != null) ? page : 0;
        int pageSize = (size != null) ? size : 10;
        String sortField = (sortBy != null) ? sortBy : "reviewedAt";
        String sortDirection = (direction != null) ? direction : "asc";

        return ResponseEntity.ok(
                reviewService.getReviewsPaginated(promptId, pageNum, pageSize, sortField, sortDirection)
        );
    }

    @GetMapping("/{id}")
    public ResponseEntity<Review> getReview(
            @PathVariable UUID id) {

        return ResponseEntity.ok(
                reviewService.getReviewById(id)
        );
    }

    @GetMapping("/{promptId}/summary")
    public ResponseEntity<ReviewSummaryResponse> getSummary(
            @PathVariable UUID promptId) {

        return ResponseEntity.ok(
                reviewService.getReviewSummary(promptId)
        );
    }

    @GetMapping("/digest/latest")
    public ResponseEntity<ReviewDigestResponse> getLatestDigest() {

        ReviewDigestResponse digest =
                reviewDigestService.getLatestDigest();

        if (digest == null) {
            return ResponseEntity.noContent().build();
        }

        return ResponseEntity.ok(digest);
    }
}