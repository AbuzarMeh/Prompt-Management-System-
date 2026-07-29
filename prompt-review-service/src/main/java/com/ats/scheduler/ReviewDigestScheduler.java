package com.ats.prompt_review_service.prompt_review.scheduler;

import com.ats.prompt_review_service.prompt_review.service.ReviewDigestService;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class ReviewDigestScheduler {

    private final ReviewDigestService reviewDigestService;

    public ReviewDigestScheduler(
            ReviewDigestService reviewDigestService) {

        this.reviewDigestService = reviewDigestService;
    }

    @Scheduled(fixedDelayString = "${digest.interval.ms}")
    public void generateDigest() {

        reviewDigestService.refreshDigest();
    }
}