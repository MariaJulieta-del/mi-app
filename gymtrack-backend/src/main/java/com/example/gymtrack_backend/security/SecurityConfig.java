package com.example.gymtrack_backend.security;

import org.springframework.security.authorization.AuthenticatedAuthorizationManager;
import org.springframework.security.authorization.AuthorityAuthorizationManager;
import org.springframework.security.authorization.AuthorizationManagers;

import lombok.RequiredArgsConstructor;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.AuthenticationProvider;
import org.springframework.security.authentication.ProviderManager;
import org.springframework.security.authentication.dao.DaoAuthenticationProvider;
import org.springframework.security.config.annotation.authentication.configuration.AuthenticationConfiguration;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;

import java.util.List;

/**
 * Configuración central de Spring Security.
 *
 * Reglas:
 *  - /api/v1/auth/** → público (login, registro)
 *  - Todo lo demás  → requiere JWT válido
 *  - CSRF deshabilitado (API REST stateless)
 *  - Sesión STATELESS (el estado vive en el token)
 */
@Configuration
@EnableWebSecurity
@EnableMethodSecurity        // habilita @PreAuthorize en controllers
@RequiredArgsConstructor
public class SecurityConfig {

    private final JwtAuthenticationFilter jwtAuthFilter;
    private final com.example.gymtrack_backend.demo.DemoFiltro demoFiltro;
    private final UserDetailsService      userDetailsService;

    @org.springframework.beans.factory.annotation.Value("${app.cors.allowed-origins}")
    private String corsOrigins;

    // ── SecurityFilterChain ──────────────────────────────────────────────────
    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        http
            .csrf(AbstractHttpConfigurer::disable)
            .cors(cors -> cors.configurationSource(corsConfigurationSource()))
            .sessionManagement(sess ->
                    sess.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(auth -> auth
                    // Solo ADMIN puede registrar nuevos usuarios (va antes que /auth/**: gana la primera regla)
                    .requestMatchers(HttpMethod.POST, "/api/v1/auth/register").hasRole("ADMIN")
                    // Login y demás de /auth: públicos (cambiar PIN o contraseña se protege con @PreAuthorize)
                    .requestMatchers("/api/v1/auth/**").permitAll()
                    // Profesores: solo ADMIN
                    .requestMatchers("/api/v1/profesores", "/api/v1/profesores/**").hasRole("ADMIN")
                    // Pantalla de recepción (ROLE_KIOSCO): solo el QR vigente y los últimos ingresos
                    .requestMatchers(HttpMethod.GET, "/api/v1/asistencias/qr-actual", "/api/v1/kiosco/ultimos").authenticated()
                    // Salud del servicio (lo consulta Render)
                    .requestMatchers(HttpMethod.GET, "/api/v1/salud").permitAll()
                    // Marca del gimnasio (nombre, logo, color): se muestra antes de iniciar sesión
                    .requestMatchers(HttpMethod.GET, "/api/v1/configuracion/marca").permitAll()
                    // El resto requiere un usuario autenticado que NO sea una pantalla de recepción
                    .anyRequest().access(AuthorizationManagers.allOf(
                            AuthenticatedAuthorizationManager.authenticated(),
                            AuthorizationManagers.not(AuthorityAuthorizationManager.hasRole("KIOSCO"))))
            )
            // Sin sesión → 401 (antes respondía 403 y no se distinguía de "sin permiso")
            .exceptionHandling(ex -> ex.authenticationEntryPoint((req, res, e) -> {
                // Con sesión válida pero sin permiso (ej. la pantalla de recepción) → 403; sin sesión → 401
                boolean conSesion = Boolean.TRUE.equals(req.getAttribute(JwtAuthenticationFilter.CON_SESION));
                res.setStatus(conSesion ? 403 : 401);
                res.setContentType("application/json");
                res.setCharacterEncoding("UTF-8");
                res.getWriter().write(conSesion ? "{\"error\":\"No tenés permiso para realizar esta acción\"}" : "{\"error\":\"Tenés que iniciar sesión\"}");
            }))
            .headers(h -> h
                    .httpStrictTransportSecurity(hsts -> hsts.includeSubDomains(true).maxAgeInSeconds(31536000))
                    .referrerPolicy(r -> r.policy(org.springframework.security.web.header.writers.ReferrerPolicyHeaderWriter.ReferrerPolicy.STRICT_ORIGIN_WHEN_CROSS_ORIGIN)))
            .authenticationProvider(authenticationProvider())
            .addFilterBefore(jwtAuthFilter, UsernamePasswordAuthenticationFilter.class)
            // Demo pública: copia de datos del visitante (no hace nada fuera del modo demo)
            .addFilterBefore(demoFiltro, JwtAuthenticationFilter.class);

        return http.build();
    }

    // ── CORS ─────────────────────────────────────────────────────────────────
    @Bean
    public CorsConfigurationSource corsConfigurationSource() {
        CorsConfiguration config = new CorsConfiguration();
        // Solo los orígenes del frontend (CORS_ORIGINS, separados por coma)
        config.setAllowedOrigins(java.util.Arrays.stream(corsOrigins.split(","))
                .map(String::trim).filter(o -> !o.isEmpty()).toList());
        config.setAllowedMethods(List.of("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"));
        config.setAllowedHeaders(List.of("Authorization", "Content-Type", "X-Socio-Id", "Idempotency-Key"));
        // El token viaja en el header Authorization, no en cookies
        config.setAllowCredentials(false);

        UrlBasedCorsConfigurationSource source = new UrlBasedCorsConfigurationSource();
        source.registerCorsConfiguration("/**", config);
        return source;
    }

    // ── Beans de autenticación ───────────────────────────────────────────────
    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    @Bean
    public AuthenticationProvider authenticationProvider() {
        DaoAuthenticationProvider provider = new DaoAuthenticationProvider(userDetailsService);
        provider.setPasswordEncoder(passwordEncoder());
        return provider;
    }

    @Bean
    public AuthenticationManager authenticationManager() {
        return new ProviderManager(authenticationProvider());
    }
}
