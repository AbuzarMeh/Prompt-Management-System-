package com.ats.prompt_service;

import com.ats.prompt_service.config.JwtProperties;
import com.ats.prompt_service.config.AuthenticationProperties;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import com.ats.prompt_service.config.CloudinaryProperties;

@SpringBootApplication
@EnableConfigurationProperties({
        JwtProperties.class,
        AuthenticationProperties.class,
		CloudinaryProperties.class
})

public class PromptServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(PromptServiceApplication.class, args);
		
    }

}
