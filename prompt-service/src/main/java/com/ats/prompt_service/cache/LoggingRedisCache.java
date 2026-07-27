package com.ats.prompt_service.cache;

import org.springframework.data.redis.cache.RedisCache;
import org.springframework.data.redis.cache.RedisCacheConfiguration;
import org.springframework.data.redis.cache.RedisCacheWriter;
import org.springframework.cache.Cache;

public class LoggingRedisCache extends RedisCache {

    protected LoggingRedisCache(
            String name,
            RedisCacheWriter cacheWriter,
            RedisCacheConfiguration cacheConfiguration) {

        super(name, cacheWriter, cacheConfiguration);
    }

    @Override
    public ValueWrapper get(Object key) {

        ValueWrapper value = super.get(key);

        if (value != null) {
            System.out.println("CACHE HIT  -> " + getName() + "::" + key);
        } else {
            System.out.println("CACHE MISS -> " + getName() + "::" + key);
        }

        return value;
    }
}