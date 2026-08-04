package com.ats.prompt_service.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.SecurityRequirement;
import io.swagger.v3.oas.models.security.SecurityScheme;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class OpenApiConfig {

    private static final String SECURITY_SCHEME_NAME = "bearerAuth";

        @Bean
        public OpenAPI customOpenAPI() {
                SecurityScheme securityScheme = new SecurityScheme()
                        .name(SECURITY_SCHEME_NAME)
                        .type(SecurityScheme.Type.HTTP)
                        .scheme("bearer")
                        .bearerFormat("JWT");

                return new OpenAPI()
                        .info(new Info()
                                .title("Prompt Service API")
                                .version("1.0.0")
                                .description("REST API for creating, updating, searching, and managing AI prompts.")
                                .contact(new io.swagger.v3.oas.models.info.Contact().name("Adept Tech Solutions"))
                                .license(new io.swagger.v3.oas.models.info.License().name("Proprietary")))
                        .schemaRequirement(SECURITY_SCHEME_NAME, securityScheme)
                        .addSecurityItem(new SecurityRequirement().addList(SECURITY_SCHEME_NAME));
                }
        }