package com.ats.prompt_review_service.prompt_review.service;

import com.ats.prompt_review_service.prompt_review.config.AsyncExecutorProperties;
import com.ats.prompt_review_service.prompt_review.entity.Review;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.LocalDateTime;
import java.util.UUID;

@Service
public class NotificationService {

    private static final Logger logger =
            LoggerFactory.getLogger(NotificationService.class);

    private static final Path NOTIFICATION_LOG =
            Path.of("notifications.log");

    private final AsyncExecutorProperties properties;

    public NotificationService(AsyncExecutorProperties properties) {
        this.properties = properties;
    }

    @Async("notificationTaskExecutor")
    public void sendReviewNotification(Review review) {

        try {

            logger.info("Starting async notification...");

            Thread.sleep(properties.getDelayMs());

            String notification = String.format(
                "%s | Reviewer=%s | Prompt=%s | Score=%d%n",
                LocalDateTime.now(),
                review.getReviewerName(),
                review.getPromptId(),
                review.getScore()
        );

            Files.writeString(
                    NOTIFICATION_LOG,
                    notification,
                    StandardOpenOption.CREATE,
                    StandardOpenOption.APPEND
            );

            logger.info("Notification written successfully.");

        } catch (InterruptedException ex) {

            Thread.currentThread().interrupt();

            logger.error("Notification thread interrupted.", ex);

        } catch (IOException ex) {

            logger.error("Failed to write notification.", ex);
        }
    }
}