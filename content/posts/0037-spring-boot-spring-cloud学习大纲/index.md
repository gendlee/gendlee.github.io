---
title: "0037 Spring Boot + Spring Cloud学习大纲"
date: 2026-12-01
draft: false
slug: "0037-spring-boot-spring-cloud学习大纲"
tags: []
categories: ["架构设计"]
summary: ""
showToc: true
TocOpen: false
---

## **阶段一：Spring Boot（4～5 周）**

| 顺序 | 学习模块 | 必须掌握的内容 |
| --- | --- | --- |
| 1 | Spring 核心 | IoC、DI、Bean、ApplicationContext、生命周期 |
| 2 | 配置体系 | 自动配置、条件装配、Configuration、Profiles |
| 3 | Web 开发 | Spring MVC、DispatcherServlet、参数绑定、异常处理 |
| 4 | 数据访问 | JdbcTemplate、Spring Data JPA、事务管理 |
| 5 | 高级机制 | AOP、代理机制、事件机制、异步执行 |
| 6 | 测试体系 | JUnit、Mockito、Spring Boot Test、集成测试 |
| 7 | 生产运维 | Actuator、健康检查、Metrics、Logging、优雅停机 |

其中，以下五个知识点建议深入研究：

- **自动配置机制：** Spring Boot 是如何根据 Classpath、配置属性和条件决定装配哪些 Bean 的？
- **Bean 生命周期：** Bean 从创建到销毁经历哪些阶段？BeanPostProcessor 起什么作用？
- **代理机制：** Spring AOP、事务管理为什么依赖代理？为什么同类内部方法调用可能导致事务失效？
- **事务机制：** `@Transactional` 如何实现？传播行为、隔离级别、回滚规则如何影响实际业务？
- **配置加载：** 配置文件、环境变量、命令行参数、Profile 的优先级如何确定？

这些知识点是理解 Spring Boot 的核心。

## **阶段二：Spring Cloud（4～5 周）**

Spring Cloud 不应该仅仅学习组件 API，而应该围绕分布式系统的典型问题展开。

| 顺序 | 模块 | 必须掌握的内容 |
| --- | --- | --- |
| 1 | 微服务基础 | 服务拆分、服务边界、服务治理 |
| 2 | 服务发现 | 注册中心、服务实例、健康状态 |
| 3 | 远程调用 | OpenFeign、HTTP 调用、超时 |
| 4 | 负载均衡 | Spring Cloud LoadBalancer |
| 5 | 网关 | Spring Cloud Gateway、路由、过滤器 |
| 6 | 配置中心 | Spring Cloud Config、配置刷新 |
| 7 | 容错机制 | Circuit Breaker、Resilience4j、限流、降级 |
| 8 | 消息通信 | Spring Cloud Stream、消息可靠性 |
| 9 | 可观测性 | Micrometer、Tracing、日志关联 |

建议重点理解这几个分布式系统问题：

1. 服务实例宕机后，调用方如何发现？
2. 服务调用超时和线程池耗尽有什么关系？
3. 重试为什么可能放大故障？
4. 熔断和降级有什么区别？
5. 分布式事务为什么比本地事务复杂？
6. 网关、注册中心、负载均衡各自解决什么问题？
7. 如何实现跨服务的链路追踪？

Spring Cloud 的本质是帮助开发者解决分布式系统中的配置管理、服务发现、路由、负载均衡、熔断和消息通信等问题。

## **三、官方文档应该怎么读？**

这里有一个很重要的技巧：

**不要把 Reference Documentation 当教材从第一页读到最后一页。**

官方文档本质上是知识参考手册。推荐使用三层阅读策略。

**第一层：概念性阅读**

必须精读

阅读模块的 Overview、Introduction、Core Concepts。

目标：知道它解决什么问题，为什么需要它。

**第二层：实践性阅读**

必须动手

阅读 Getting Started、Usage、Configuration、Examples。

目标：自己写代码，实现最小可运行案例。

**第三层：原理性阅读**

重点章节深入

阅读 How It Works、Extension Points、Auto-configuration、Internals 等相关内容。

目标：能够解释框架为什么这么设计，出现问题时如何排查。

### **官方学习资料**

[What's New in Spring Boot 3.4.0](https://images.openai.com/static-rsc-4/nvrlbGk_VFlK63VdV2LHIGKnnFOoS5VsBaG-dVk-Cffiv9-pSFvbPjQsiDr2MbVuVUp_SKMM33F4OJDPrBJ9DjW2KABzqNc6NTamByRxQLAYbX_-kWAb05eQGQEUp_QqIKTv5DlR4YSxDfwItz6jpBaL3pHPoJ5kRzr17VsgycQ?purpose=inline)

**Spring Boot 官方文档**

主要学习资料，建议收藏

[Spring Boot Documentation](https://docs.spring.io/spring-boot/documentation.html?utm_source=chatgpt.com)

[[QueryDsl] 기간별 판매 통계 조회 메서드 수정하기 - 2부](https://images.openai.com/static-rsc-4/H2qpgHRLJly8cXC8HRUomFn24FgqRFzXEH0YUssuGmCoRZGUqnp_JrjQsYW3siJyFLkdsQRFkBlHY1NQPq2wfpiHqRsCnSC8mLdtARjVk-VqBdabPg6oygvBH0aOK4W6j7xqKFdpIcWe_MbOG-J4_vctV7918sNtljQXC5BV5zc?purpose=inline)

**Spring Framework 官方文档**

补充 IoC、AOP、事务、MVC 等底层知识

[Spring Framework Reference](https://docs.spring.io/spring-framework/reference/?utm_source=chatgpt.com)

[Spring Cloud - Blueprint for Successful Microservices | e4developer](https://images.openai.com/static-rsc-4/gJRVS6z5xWKKK79SAs5jfKT4f9r10lKt1nfwzdhrrPh2viBfy4qhwMHMwEdOiVZzCODW2j4fIuIStQDqRz80WG3My1AmkNXW-O9zMLx7dlQunc5vmD24KQbMVVZWM8e4DZNI02jTHRr0fSfSX4P4KL0icOnMfGUPQGw8a6IjuMM?purpose=inline)

**Spring Cloud 官方文档**

微服务组件及分布式系统

[Spring Cloud Reference](https://docs.spring.io/spring-cloud/docs/current/reference/htmlsingle/spring-cloud.html?utm_source=chatgpt.com)

[The Spring Modulith: Monolithic but Manageable | by Ritesh Shergill | Medium](https://images.openai.com/static-rsc-4/swENxUQ_3rpOxENeuztvof_oXEDS70vN4u4R35rWBOnYSmOckGUibHZLiqh0seqbKkm0QOh4ajlDFr67lc4Wi4bmYhHJ8GPxjygzwFzemFa0OhwvqMEDBp0U0ChwvmtmzWdODoxY8CfI9XJv0Mh5vEhD9fQ48n5DyTSAhNYd5-A?purpose=inline)

**Spring 官方实战指南**

适合边阅读边写代码

[Spring Guides](https://spring.io/guides/?utm_source=chatgpt.com)

注意一个容易踩的坑：Spring Boot 和 Spring Cloud 有严格的版本兼容关系。学习时先确定一个 Spring Boot 版本，再根据官方 Release Train 对照表选择兼容的 Spring Cloud 版本。不要直接复制网上不同年代的依赖配置。
