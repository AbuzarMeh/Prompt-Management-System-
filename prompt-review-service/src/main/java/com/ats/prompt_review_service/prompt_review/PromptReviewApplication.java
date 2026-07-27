package com.ats.prompt_review_service.prompt_review;

import com.ats.prompt_review_service.prompt_review.config.JwtProperties;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
@EnableConfigurationProperties(JwtProperties.class)
public class PromptReviewApplication {

    public static void main(String[] args) {
        SpringApplication.run(PromptReviewApplication.class, args);
    }
}