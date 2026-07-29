package com.ats.prompt_review_service.prompt_review.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "notification.executor")
public class AsyncExecutorProperties {

    /**
     * Minimum number of threads kept alive.
     */
    private int corePoolSize = 2;

    /**
     * Maximum number of threads.
     */
    private int maxPoolSize = 4;

    /**
     * Queue capacity before rejecting tasks.
     */
    private int queueCapacity = 20;

    /**
     * Thread name prefix.
     */
    private String threadNamePrefix = "notification-thread-";

    /**
     * Artificial delay (in milliseconds) to simulate
     * a slow notification.
     */
    private long delayMs = 5000;

    public int getCorePoolSize() {
        return corePoolSize;
    }

    public void setCorePoolSize(int corePoolSize) {
        this.corePoolSize = corePoolSize;
    }

    public int getMaxPoolSize() {
        return maxPoolSize;
    }

    public void setMaxPoolSize(int maxPoolSize) {
        this.maxPoolSize = maxPoolSize;
    }

    public int getQueueCapacity() {
        return queueCapacity;
    }

    public void setQueueCapacity(int queueCapacity) {
        this.queueCapacity = queueCapacity;
    }

    public String getThreadNamePrefix() {
        return threadNamePrefix;
    }

    public void setThreadNamePrefix(String threadNamePrefix) {
        this.threadNamePrefix = threadNamePrefix;
    }

    public long getDelayMs() {
        return delayMs;
    }

    public void setDelayMs(long delayMs) {
        this.delayMs = delayMs;
    }

}