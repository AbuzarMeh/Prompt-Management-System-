package com.ats.prompt_service.cache;

import org.springframework.data.redis.cache.RedisCache;
import org.springframework.data.redis.cache.RedisCacheConfiguration;
import org.springframework.data.redis.cache.RedisCacheManager;
import org.springframework.data.redis.cache.RedisCacheWriter;

import java.util.Map;

public class LoggingRedisCacheManager extends RedisCacheManager {

    private final RedisCacheWriter cacheWriter;
    private final RedisCacheConfiguration cacheConfiguration;

    public LoggingRedisCacheManager(
            RedisCacheWriter cacheWriter,
            RedisCacheConfiguration cacheConfiguration) {

        super(cacheWriter, cacheConfiguration);
        this.cacheWriter = cacheWriter;
        this.cacheConfiguration = cacheConfiguration;
    }

    @Override
    protected RedisCache createRedisCache(
            String name,
            RedisCacheConfiguration cacheConfig) {

        return new LoggingRedisCache(
                name,
                cacheWriter,
                cacheConfig != null ? cacheConfig : cacheConfiguration
        );
    }
}