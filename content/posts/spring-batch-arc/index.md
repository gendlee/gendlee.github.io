---
title: "0039 Spring Batch Architecture"
date: 2026-12-30
draft: false
slug: "spring-batch-arc"
tags: ["Spring"]
categories: ["CS基础"]
summary: "Spring Batch Architecture 官方文档解读"
showToc: true
TocOpen: false
---

这篇文档主要讲一件事：

**如何设计一个稳定、高效、可扩展的大批量数据处理系统。**

它不只是介绍 Spring Batch 的几个类，而是从企业级批处理系统的角度，讲解架构分层、数据处理策略、并发控制、分区处理、死锁预防等问题。

我按照原文的章节顺序，同时把一些比较生硬的技术表达换成容易理解的大白话，并结合实际 Java + Spring Batch 项目解释。

# **一、Spring Batch 的整体架构（Spring Batch Architecture）**

Spring Batch 在设计时考虑了不同用户的需求，因此采用了分层架构。

整个架构分成三个主要部分：

![image.png](images/01-image.png)

[Top Spring Batch Interview Questions | JavaInUse](https://images.openai.com/static-rsc-4/nRnHAfwU0jVLuUk94wWguGDCKf8Dg1_YxJDh_lrAD6GRpxkQIYwhXQvsd7dyeYwkLePGOSNqDPSZP9C3oJ4RXJvqsPtAbZxDDAGRlKBht8K6_QZlmpDX7DbtYhIvrbbaYNV6lAbrBDzxyQYHMBV8747bq2GlPcQJ-pPY0Ir1KJE?purpose=inline)

[javainuse.com](https://www.javainuse.com/spring/sprbatch_interview?utm_source=chatgpt.com)

### **1. Application（应用层）**

这是开发人员真正编写业务代码的地方。

例如：

- 读取银行客户数据。
- 计算账户利息。
- 批量更新账户余额。
- 生成交易明细文件。
- 将数据从一个数据库迁移到另一个数据库。

简单来说：**应用层负责具体做什么。**

### **2. Batch Core（批处理核心层）**

这是 Spring Batch 框架的核心运行部分。

它负责启动、管理和控制 Batch Job。

主要包含：

| 核心组件 | 大白话解释 |
| --- | --- |
| JobOperator | Job 的操作管理入口，例如启动、停止、重启 |
| Job | 一个完整的批处理任务 |
| Step | Job 中的一个处理步骤 |

举个例子：

假设每天凌晨需要执行银行客户数据清理任务：

- Job：客户数据清理任务。
- Step 1：读取待清理客户。
- Step 2：检查客户状态。
- Step 3：清理符合条件的数据。
- Step 4：生成处理报告。

Batch Core 就负责组织和控制这些步骤的执行。

### **3. Infrastructure（基础设施层）**

这一层提供通用的基础能力，供应用层和核心层共同使用。

例如：

- ItemReader：读取数据。
- ItemWriter：写入数据。
- RetryTemplate：失败重试。
- 各种通用服务和工具类。

**可以把它理解为 Spring Batch 提供的公共工具箱。**

### **三层之间的关系**

简单总结：

| 层次 | 负责什么 | 类比 |
| --- | --- | --- |
| Application | 业务逻辑 | 干活的人 |
| Batch Core | 任务调度与执行控制 | 项目经理 |
| Infrastructure | 通用技术能力 | 工具箱 |

# **二、批处理系统的基本设计原则（General Batch Principles and Guidelines）**

这一部分非常重要。

Spring 官方总结了一些设计批处理系统时应该遵守的原则。

我逐条解释。

### **原则 1：批处理架构和在线业务架构必须一起考虑**

原文：

> Remember that a batch architecture typically affects on-line architecture and vice versa.
> 

大白话：

批处理系统和在线业务系统不是独立存在的，它们经常会操作同一批数据，因此必须一起考虑。

举个例子：

银行有一个账户余额表。

- 在线系统：用户转账、取款、存款。
- 批处理系统：凌晨批量计算账户利息。

如果批处理系统长时间锁住账户记录，在线系统就可能无法正常办理业务。

反过来，如果在线系统一直修改账户数据，也可能影响批处理的结果。

所以设计时要考虑：

- 两边是否操作相同的数据？
- 是否存在锁冲突？
- 如何控制事务提交？
- 是否需要避免相互影响？

**不要等到批处理上线后，才发现它影响了在线交易。**

### **原则 2：尽量简化批处理逻辑**

不要在一个 Batch Job 里面堆积过于复杂的业务逻辑。

例如，不建议把以下所有事情都塞进一个 Step：

- 读取数据。
- 数据校验。
- 数据转换。
- 业务计算。
- 数据更新。
- 文件生成。
- 异常处理。

应该根据业务职责合理拆分。

这样更容易维护、测试和排查问题。

### **原则 3：让数据和计算尽可能靠近**

原文：

> Keep the processing and storage of data physically close together.
> 

大白话：

**数据放在哪里，尽可能就在附近处理，不要反复搬运数据。**

例如：

你的 Oracle 数据库有 1000 万条记录。

不合理的做法：

1. 从 Oracle 查询 1000 万条数据。
2. 全部传输到 Java 应用。
3. Java 逐条计算。
4. 再将结果逐条写回 Oracle。

这种方式会产生大量网络 I/O。

更好的方式：

- 尽可能利用 SQL 完成数据库擅长的计算。
- Java 只处理必须由应用程序完成的业务逻辑。
- 减少不必要的数据传输。

### **原则 4：尽可能减少系统资源消耗，特别是 I/O**

I/O 是批处理性能的重要影响因素。

官方特别强调：尽可能减少磁盘和其他物理 I/O，能在内存中完成的操作尽量在内存中完成。

例如：

假设处理 100 万条数据时，每条数据都需要查询一份相同的参数配置。

错误做法：

每处理一条记录，就查询一次数据库。

正确做法：

启动任务时先查询一次，将配置放入内存缓存，后续直接使用。

### **原则 5：重点检查 SQL，避免不必要的 I/O**

官方列出了四种常见问题。

**问题一：每次事务都重新读取本来可以缓存的数据。**

例如：

一个配置表只有 100 条记录，每个 Chunk 都重新查询。

实际上可以提前读取并缓存。

**问题二：同一个事务内重复读取相同数据。**

例如：

同一个事务中，前面的业务逻辑已经读取过客户信息，后面的业务逻辑又重新查询一次。

应该尽可能复用已有数据。

**问题三：产生不必要的全表扫描或索引扫描。**

例如：

```sql
SELECT *
FROM ACCOUNT
WHERE STATUS = 'A';
```

如果 STATUS 没有合适的索引，而且数据量很大，就可能产生大量扫描。

需要结合执行计划优化。

**问题四：SQL 的 WHERE 条件没有指定关键字段。**

例如：

```sql
UPDATE ACCOUNT
SET STATUS = 'C';
```

这可能导致整张表的数据都被更新。

如果只想更新指定账户，应该带上对应的业务主键或其他合理的过滤条件。

### **原则 6：不要重复做相同的事情**

例如：

每天处理 100 万笔交易，需要统计交易总金额。

不好的设计：

- 第一次批处理计算交易。
- 第二次批处理重新读取全部交易。
- 再计算交易总额。

更好的设计：

在第一次处理交易时，就同步累计交易金额。

后面的报表直接读取累计结果。

当然，前提是业务允许这样设计，并且累计结果具备可靠的恢复和一致性机制。

### **原则 7：提前分配足够的内存**

尽量避免程序运行过程中频繁扩容、重新分配内存。

例如：

如果预估需要处理 10 万条记录，可以根据实际情况合理设置集合容量。

但也不能盲目把全部数据放入内存，要考虑 JVM 堆内存和 GC 压力。

### **原则 8：永远假设数据可能存在问题**

不要假设输入数据一定正确。

例如：

- 金额字段为空。
- 日期格式错误。
- 文件记录数量不一致。
- 同一笔交易重复出现。
- 账户不存在。
- 数据之间存在不一致。

需要建立足够的数据校验机制。

**批处理最怕的不是处理失败，而是处理成功了，却产生了错误数据。**

### **原则 9：尽可能使用校验和（Checksum）**

例如：

一个外部系统传过来 100 万条交易记录。

文件最后可以增加一条汇总记录：

- 文件总记录数：1000000。
- 交易金额合计：100000000。
- 关键字段汇总值。

处理完成后，系统重新计算这些值，与文件尾部的汇总信息进行比对。

这样可以发现：

- 数据丢失。
- 数据重复。
- 文件传输不完整。
- 数据内容异常。

### **原则 10：尽早进行压力测试**

不要等到上线前才进行压力测试。

应该尽早在接近生产的环境中，使用真实规模的数据进行测试。

重点关注：

- 数据量。
- 执行时间。
- CPU 使用率。
- 内存占用。
- 数据库连接数。
- SQL 执行效率。
- 锁等待和死锁。
- I/O 消耗。

例如，测试 1 万条数据没问题，不代表处理 1000 万条数据也没问题。

### **原则 11：文件备份和数据库备份同样重要**

大型批处理系统经常依赖文件。

例如：

- 上游系统传入的交易文件。
- 批处理生成的对账文件。
- 批处理生成的报表文件。

不能只关注数据库备份，还必须建立文件备份机制。

而且备份机制必须定期验证，确保真正能够恢复。

# **三、批处理策略（Batch Processing Strategies）**

这一部分开始讲如何设计一个完整的批处理业务。

官方建议：

**不要一开始就考虑 Job 和 Step 怎么写，而是先把业务拆分成一系列标准化的处理步骤。**

### **1. 六种常见的批处理应用类型**

**① Conversion Applications（数据转换）**

将外部系统提供的数据，转换成内部系统统一使用的标准格式。

例如：上游系统传来 CSV 文件，转换成银行内部标准交易格式。

**② Validation Applications（数据校验）**

检查输入和输出的数据是否正确、一致。

例如：检查文件头、文件尾、记录数量、金额合计以及字段合法性。

**③ Extract Applications（数据提取）**

从数据库或文件中读取数据，根据条件筛选，再写入输出文件。

例如：提取当天所有成功的交易记录，生成交易文件。

**④ Extract/Update Applications（提取并更新）**

读取数据，根据读取到的内容更新数据库或输出文件。

例如：读取账户状态，根据业务规则更新账户信息。

**⑤ Processing and Updating Applications（业务处理与更新）**

读取交易数据，查询所需的业务信息，进行业务计算，并更新数据库或生成输出数据。

例如：读取账户交易，计算利息，更新账户余额。

**⑥ Output/Format Applications（输出格式化）**

将处理结果转换为规定的输出格式，用于打印、传输或其他系统使用。

例如：将处理结果转换成对账文件，发送给其他银行系统。

除此之外，如果某些业务逻辑无法通过上述标准模块完成，也可以单独开发应用程序来实现。

### **2. 常见的辅助处理步骤**

除了主要业务步骤，还可能需要一些通用工具步骤。

| 类型 | 大白话解释 | 举例 |
| --- | --- | --- |
| Sort（排序） | 按指定字段重新排列数据 | 按账户编号排序 |
| Split（拆分） | 根据条件把一个文件拆成多个文件 | 按地区拆分交易文件 |
| Merge（合并） | 将多个文件合并为一个文件 | 合并多个分行的交易文件 |

### **3. 根据数据来源划分批处理**

批处理还可以根据数据从哪里来进行分类。

| 类型 | 数据来源 | 举例 |
| --- | --- | --- |
| Database-driven | 数据库 | 从 Oracle 读取交易记录 |
| File-driven | 文件 | 读取上游系统提供的 CSV 文件 |
| Message-driven | 消息队列 | 从 MQ 读取业务消息 |

### **4. 选择合适的处理策略**

设计批处理系统时，需要考虑三个重要因素：

1. 预计处理的数据量有多大？
2. 是否需要和在线业务或其他批处理同时运行？
3. 可用的批处理时间窗口有多长？

例如：

银行规定凌晨 1 点到 5 点完成日终批处理。

如果有 1000 万条记录，必须在 4 小时内处理完，就需要考虑是否使用并行处理、分区处理等方案。

官方将处理策略按照实现复杂度从低到高分为以下几种：

| 策略 | 含义 | 复杂度 |
| --- | --- | --- |
| ① Offline Batch | 在独立的批处理窗口运行 | 低 |
| ② Concurrent Batch | 批处理与在线业务同时运行 | 较低 |
| ③ Parallel Processing | 多个不同的 Job 或任务同时运行 | 中 |
| ④ Partitioning | 同一个 Job 拆分成多个实例并行运行 | 较高 |
| ⑤ Combination | 组合使用以上策略 | 最高 |

注意：这些策略可以组合使用，并不是互斥关系。

### **5. 事务提交和锁管理**

官方特别强调：

**批处理采用什么事务提交策略、什么锁策略，取决于具体的处理业务。**

而且在线业务和批处理必须采用协调一致的设计。

通常有两种锁管理思路：

- 使用数据库本身的锁机制。
- 自己建立额外的锁管理服务。

第二种方式可以通过专门的数据库表记录资源的锁定状态，决定某个程序是否可以访问资源。

还可以增加重试机制：遇到锁冲突时，不立即终止任务，而是等待一段时间后重新尝试。

# **四、四种主要处理模式**

这一部分是整篇文档最值得认真研究的内容，尤其是涉及并发、事务、锁和分区。

## **4.1 普通批处理（Normal Processing in a Batch Window）**

![image.png](images/02-image-1.png)

[PPT - Three-tier Architecture PowerPoint Presentation, free download - ID:6795335](https://images.openai.com/static-rsc-4/7Rm21p3GUOML51lLdiSCerjucJZataFMqDFcZ4Fo4WcgPT7MCAS6ZBsWmYkC64Fb4dW1WSDMFtYWHbYdXBKaHYw0X1pjbwimcEjuOrsuTEfPYSJjcDUyJc4RM_FILHcJGGhFPT_nU-RXHqjVVXWNe0FBqD2iDpWbMhb_Bq5B3LM?purpose=inline)

[slideserve.com](https://www.slideserve.com/eliana-bradley/three-tier-architecture-powerpoint-ppt-presentation?utm_source=chatgpt.com)

这是最简单的批处理模式。

假设：

- 每天凌晨 1 点启动。
- 没有在线业务访问这些数据。
- 没有其他批处理任务同时操作这些数据。
- 处理完所有数据后统一提交事务。

那么可以采用：

**整个批处理完成后，一次性提交事务。**

但是官方提醒：

不要因为现在任务简单，就认为以后也会这么简单。

随着业务发展：

- 数据量可能越来越大。
- 业务逻辑可能越来越复杂。
- 可能需要与在线业务并行。
- 可能需要支持失败重启。

如果最初设计成只有一个提交点，那么以后增加重启恢复能力可能会非常困难。

因此，即使是简单的批处理，也应该提前考虑：

- 事务提交机制。
- 失败恢复机制。
- 断点续跑机制。

## **4.2 批处理与在线业务同时运行（Concurrent Batch or Online Processing）**

![image.png](images/03-image-2.png)

[Introducing Open Source AWS CardDemo for Mainframe Modernization   | AWS Open Source Blog](https://images.openai.com/static-rsc-4/1XUhKOdY5hl_clvI3ed5AIafu4kQIaY0Lr8wSo2KVKvGA0Y8GMxfYS0185P-0tfEn-EmSeqXHKQc-Hhs_KSGaStZO6Q2WTFROAsWMvysofUXgNaZuv2fobMEqJ5BSt6humGrupzFySPRXu-5ix2aa4C3gmy4f0S3lNjfdcecdWQ?purpose=inline)

[aws.amazon.com](https://aws.amazon.com/blogs/opensource/introducing-open-source-aws-carddemo-for-mainframe-modernization/?utm_source=chatgpt.com)

这是企业系统中非常常见的场景。

例如：

- 白天：用户通过网银进行转账。
- 夜间：批处理程序计算账户利息。
- 两边都需要操作账户表。

这时候最重要的是：不能让批处理长期占用在线业务需要的数据。

官方提出两个要求：

**第一：锁定时间尽可能短。**

不要让批处理长时间锁住在线业务需要访问的数据。

**第二：每处理一小批事务，就应该提交一次。**

例如：

```
读取1000条记录
    ↓
处理1000条记录
    ↓
提交事务
    ↓
继续读取1000条
    ↓
处理1000条记录
    ↓
提交事务
```

这样可以减少锁占用时间。

注意：这里的 1000 只是示例，不是官方规定的 Chunk 大小。

### **两种逻辑锁机制**

官方还介绍了两种方式：乐观锁和悲观锁。

**① Optimistic Locking（乐观锁）**

核心思想：

先假设不会发生冲突，真正更新数据时再检查是否被别人修改过。

例如，账户表有一个 VERSION 字段：

| ACCOUNT_ID | BALANCE | VERSION |
| --- | --- | --- |
| 10001 | 1000 | 1 |

程序读取数据时，记录 VERSION=1。

之后执行更新：

```sql
UPDATE ACCOUNT
SET BALANCE = 900,
    VERSION = 2
WHERE ACCOUNT_ID = 10001
  AND VERSION = 1;
```

如果更新成功，说明数据没有被别人提前修改。

如果更新影响行数为 0，说明 VERSION 已经变化，可能是其他程序修改了数据。

此时不能直接覆盖，需要重新读取并处理冲突。

**② Pessimistic Locking（悲观锁）**

核心思想：

先假设冲突很可能发生，所以在读取数据时就先占住资源。

例如：

```sql
SELECT *
FROM ACCOUNT
WHERE ACCOUNT_ID = 10001
FOR UPDATE;
```

这会对对应记录加数据库行锁。

其他事务如果也需要修改这条记录，就可能需要等待。

官方还介绍了一种逻辑悲观锁：

在数据库中增加一个 LOCK_FLAG 字段。

例如：

| ACCOUNT_ID | LOCK_FLAG |
| --- | --- |
| 10001 | 1 |
| 10002 | 0 |

其中：

- 1：已经被占用。
- 0：可以使用。

处理程序先将记录标记为锁定状态，完成更新后再释放。

不过，设置这个标记的过程也必须保证原子性，否则仍然可能产生并发问题。

另外，需要考虑超时释放机制，避免程序异常退出后一直占用资源。

### **乐观锁和悲观锁怎么选择？**

| 对比 | 乐观锁 | 悲观锁 |
| --- | --- | --- |
| 核心思想 | 更新时检查冲突 | 提前锁住资源 |
| 适用场景 | 冲突较少 | 冲突较多 |
| 优点 | 减少锁竞争 | 数据修改过程更容易控制 |
| 缺点 | 冲突时需要重试 | 可能产生锁等待 |
| 常见方式 | VERSION 字段 | SELECT FOR UPDATE |

官方给出的经验：

- 在线应用通常更适合乐观锁。
- 批处理通常更适合悲观锁。

但这只是一般性建议，不是绝对规则。

### **特别注意：多条记录之间的锁**

如果一个业务涉及多条有关联的记录，仅仅锁住单条记录是不够的。

例如：

一次转账涉及：

- 账户 A。
- 账户 B。
- 转账记录。

如果多个任务以不同顺序锁定账户，就可能产生死锁。

因此，对于一组具有业务关联的数据，最好设计统一的锁管理机制，确保锁定规则一致。

## **4.3 并行处理（Parallel Processing）**

![image.png](images/04-image-3.png)

[Azure Batch ejecuta trabajos paralelos de gran tamaño en la nube - Azure Batch | Microsoft Learn](https://images.openai.com/static-rsc-4/2EX5T0AXw4VLOaer2UWpYSeAnrxU1Wd9sN4mTTrQVhWwUg_UPsmXXFGPOr4gQA-Zvh7df9MFEJ7t431rLs0163NqOmE0giy2sTMKjZLDZi4ljiUGRTD9QbPpikqH_ihZfYbQzUGmJcQLJZFigNBUZeP1cjkgtftqj8-_OqU9tz0?purpose=inline)

[learn.microsoft.com](https://learn.microsoft.com/es-es/azure/batch/batch-technical-overview?utm_source=chatgpt.com)

并行处理的目标：

**让多个不同的批处理任务同时执行，减少总执行时间。**

例如：

原来每天凌晨需要执行三个 Job：

```
Job A：客户数据处理  60分钟
Job B：账户数据处理  40分钟
Job C：交易数据处理  30分钟
```

串行执行：

60 + 40 + 30 = 130 分钟。

如果三个 Job 可以同时执行：

理论上可能只需要 60 分钟左右。

但这里有一个重要前提：

**这些 Job 不能因为共享资源而产生冲突。**

例如：

Job A 和 Job B 同时更新同一张数据库表，就可能产生锁冲突。

### **如何管理共享资源？**

官方建议可以设计一张控制表（Control Table）。

例如：

| RESOURCE_NAME | IN_USE |
| --- | --- |
| ACCOUNT_TABLE | Y |
| CUSTOMER_TABLE | N |
| TRADE_FILE | Y |

每个 Job 启动之前，先查询控制表，确认需要的资源是否可以使用。

如果资源已经被占用，就不能随意启动。

需要注意：

实际生产环境不能简单地先 SELECT 再 UPDATE，否则多个 Job 可能同时认为资源空闲。

必须通过事务、唯一约束或原子更新等方式保证资源申请的原子性。

### **并行处理还需要考虑什么？**

官方特别强调：

- 负载均衡。
- CPU 资源是否足够。
- 文件资源是否冲突。
- 数据库 Buffer Pool 是否充足。
- 控制表本身是否成为性能瓶颈。

不要以为线程越多，执行速度就一定越快。

## **4.4 分区处理（Partitioning）**

重点章节

![image.png](images/05-image-4.png)

[Spring Batch - Reference Documentation](https://images.openai.com/static-rsc-4/rtV0QfR1aPgzOoErlola3Ao8pw9Sl33kUNWAMpgIDkQRz4VusDNvPOmMSFvKg5Yz3YHZ-r1zHBopijrRZc4Gpjb2Hb9zcR09c_BxHODvW41RX1hT3SY7nJJZshK92DCbUxaM5n_BXytStdSxiO4HPnRNAkxKd3xk_cTDoFNZpMA?purpose=inline)

[docs.spring.io](https://docs.spring.io/spring-batch/docs/4.0.2.RELEASE/reference/html/index-single.html?utm_source=chatgpt.com)

这是 Spring Batch 中非常重要的一个概念。

先理解它与普通并行处理的区别：

- Parallel Processing：多个不同的 Job 同时执行。
- Partitioning：同一个 Job 的数据被拆分成多个部分，由多个实例同时处理。

举个例子：

你需要处理 Oracle 中的 1000 万条交易数据。

原本：

```
Job
  |
  └── Step
       |
       └── 处理1000万条数据
```

采用分区：

```
                 Job
                  |
              Master Step
                  |
       ┌──────────┼──────────┐
       |          |          |
   Worker 1   Worker 2   Worker 3
       |          |          |
   0~333万   333~666万  666~1000万
```

三个 Worker 各自处理自己的数据范围。

理论上，可以大幅缩短处理时间。

但必须满足：

**每个 Worker 只能处理分配给自己的数据，不能重复处理其他 Worker 的数据。**

分区设计必须和数据库设计紧密结合。

另外，官方提醒：数据库逻辑分区不一定意味着物理分区，虽然很多情况下物理分区也有利于性能。

### **4.4.1 分区的六种实现方式**

这是原文非常重要的部分。

#### **方式一：固定数量、平均拆分（Fixed and Even Break-Up）**

将全部数据平均分成 N 份。

例如：

1000 万条数据，拆成 10 份。

每个 Worker 处理 100 万条。

实现思路：

首先需要一个预处理步骤：

1. 统计总数据量。
2. 计算每个分区的数据范围。
3. 将范围传递给对应的 Worker。
4. 每个 Worker 根据自己的范围查询数据。

例如：

```sql
-- Worker 1
SELECT *
FROM TRADE
WHERE ID BETWEEN 1 AND 1000000;

-- Worker 2
SELECT *
FROM TRADE
WHERE ID BETWEEN 1000001 AND 2000000;
```

优点：

- 简单。
- 数据分配比较均匀。
- 每个 Worker 的任务比较明确。

缺点：

- 需要预处理计算边界。
- 数据分布不均时，实际处理时间可能不均衡。
- 动态调整分区数量不够方便。

#### **方式二：按照某个关键字段拆分（Break Up by a Key Column）**

根据业务字段，将数据分配给不同 Worker。

例如按照地区代码：

```
Worker 1：广东、广西
Worker 2：北京、上海
Worker 3：江苏、浙江
```

也可以按字段值范围划分：

```
Worker 1：0000~0999
Worker 2：1000~1999
Worker 3：2000~2999
```

数据分配有两种方法：

1. 使用分区配置表，明确指定每个字段值归哪个 Worker。
2. 使用字段值范围，自动分配。

优点：

- 不需要将全部数据提前导出。
- 可以按照业务维度拆分。
- SQL 比较容易编写。

缺点：

- 数据量可能不均匀。
- 新增字段值时可能需要重新配置。
- 不容易动态调整 Worker 数量。

例如：

如果广东有 500 万条记录，北京只有 10 万条记录，那么两个 Worker 的处理时间肯定差别很大。

#### **方式三：通过数据库视图拆分（Break Up by Views）**

直接在数据库层面创建多个 View。

例如：

```sql
CREATE VIEW V_TRADE_1 AS
SELECT *
FROM TRADE
WHERE REGION = 'GZ';

CREATE VIEW V_TRADE_2 AS
SELECT *
FROM TRADE
WHERE REGION = 'SH';
```

不同 Worker 查询不同的 View。

优点：

- 数据分配规则放在数据库层。
- Worker 的查询逻辑比较简单。

缺点：

- 每个 Worker 需要配置对应的 View。
- 新增数据分类时，需要调整 View。
- 增加或减少 Worker 时，也可能需要调整 View。

#### **方式四：增加处理状态字段（Processing Indicator）**

值得关注

这种方式比较灵活。

在业务表中增加一个处理状态字段：

```sql
ALTER TABLE TRADE
ADD PROCESS_STATUS VARCHAR2(20);
```

状态可以设计为：

```
0：未处理
1：处理中
2：处理成功
3：处理失败
```

处理过程：

```
              TRADE表
                 |
          查询未处理数据
                 |
          获取记录并加锁
                 |
          标记为处理中
                 |
          Worker执行处理
                 |
        ┌────────┴────────┐
        |                 |
      成功               失败
        |                 |
      已完成             已失败
```

这样可以启动多个 Worker，让它们共同获取未处理的数据。

每个 Worker 只获取尚未被其他 Worker 占用的记录。

例如：

```sql
SELECT *
FROM TRADE
WHERE PROCESS_STATUS = '0'
FOR UPDATE SKIP LOCKED;
```

这里的 `SKIP LOCKED` 是 Oracle 等部分数据库支持的机制，可以跳过已经被其他事务锁定的记录。

注意：实际实现还需要考虑锁定与状态更新的事务边界，避免记录长期处于处理中状态。

优点：

- Worker 数量可以比较灵活地调整。
- 不需要提前计算所有数据范围。
- 新增记录也可以自然参与处理。

缺点：

- 增加数据库写操作。
- 需要维护记录状态。
- 状态字段可能带来额外 I/O。
- 必须设计异常恢复机制。

如果本身就是需要更新业务表的批处理，这种额外写入带来的成本可能相对较低。

#### **方式五：先导出成文件，再拆分（Extract Table to a Flat File）**

处理思路：

1. 将数据库数据导出到一个文件。
2. 将文件拆分成多个小文件。
3. 每个 Worker 处理一个小文件。

例如：

```
Oracle
  |
  ↓
trade.txt
  |
  ↓
拆分
  |
  ├── trade_1.txt
  ├── trade_2.txt
  ├── trade_3.txt
  |
  ↓
多个Worker并行处理
```

优点：

- 文件拆分比较直观。
- Worker 不必直接查询同一张数据库表。
- 可以利用操作系统的文件处理工具。

缺点：

- 导出本身需要时间。
- 拆分文件也需要时间。
- 可能出现拆分成本大于并行处理收益的情况。

适合本身就以文件为输入的数据处理业务。

#### **方式六：使用 Hash 字段分配数据（Hashing Column）**

在数据库中增加一个 Hash 或分区标记字段。

例如：

| TRADE_ID | HASH_FLAG |
| --- | --- |
| 10001 | A |
| 10002 | B |
| 10003 | C |
| 10004 | A |
| 10005 | B |

假设有三个 Worker：

```
Worker 1：处理 A
Worker 2：处理 B
Worker 3：处理 C
```

查询时：

```sql
SELECT *
FROM TRADE
WHERE HASH_FLAG = 'A';
```

不同 Worker 只查询自己的数据。

如果以后增加 Worker，可以通过重新分配 HASH_FLAG，让数据分布到更多 Worker。

优点：

- 数据分配比较明确。
- 可以重新分配数据。
- 适合需要长期运行的分区架构。

缺点：

- 需要额外维护 HASH 字段。
- 需要额外的数据分配程序。
- 需要考虑新增数据如何分配。

### **六种分区方式对比**

| 方式 | 核心思想 | 主要缺点 |
| --- | --- | --- |
| 固定平均拆分 | 按记录数量拆分 | 需要预处理 |
| 关键字段拆分 | 按业务字段分配 | 数据可能不均匀 |
| View 拆分 | 数据库视图隔离 | 配置不够灵活 |
| 处理状态字段 | 谁抢到谁处理 | 增加状态维护成本 |
| 文件拆分 | 导出后拆分 | 文件导出有额外成本 |
| Hash 字段 | 按标记分配 | 需要维护分配规则 |

# **五、数据库和应用设计原则（Database and Application Design Principles）**

这一节继续讨论如何管理分区。

### **1. 建立统一的分区配置表**

官方建议：

如果采用关键字段拆分方式，最好建立一个中央分区配置表（Partition Table）。

例如：

| PROGRAM_ID | PARTITION_NO | LOW_VALUE | HIGH_VALUE |
| --- | --- | --- | --- |
| JOB001 | 1 | 1 | 100000 |
| JOB001 | 2 | 100001 | 200000 |
| JOB001 | 3 | 200001 | 300000 |

每条记录代表一个分区。

字段含义：

- PROGRAM_ID：批处理程序编号。
- PARTITION_NO：分区编号。
- LOW_VALUE：数据范围下限。
- HIGH_VALUE：数据范围上限。

这样就不需要把分区范围写死在 Java 代码里。

官方还建议：

这张表中的静态分区配置一般由 DBA 维护。

### **2. Worker 启动时应该获取自己的分区参数**

例如：

Worker 启动时收到：

```
PROGRAM_ID = JOB001
PARTITION_NO = 2
```

然后查询分区表：

```sql
SELECT LOW_VALUE, HIGH_VALUE
FROM PARTITION_CONFIG
WHERE PROGRAM_ID = 'JOB001'
AND PARTITION_NO = 2;
```

得到：

```
LOW_VALUE = 100001
HIGH_VALUE = 200000
```

接下来 Worker 只处理这个范围内的数据。

另外，分区编号应该贯穿整个处理过程：

- 输出文件需要知道数据属于哪个分区。
- 数据库更新可以记录分区信息。
- 日志需要记录分区编号。
- 错误信息也应该记录分区编号。

这样出了问题，就可以快速定位到具体的 Worker。

# **六、如何减少死锁（Minimizing Deadlocks）**

生产环境重点

当多个 Worker 同时执行，或者多个 Job 并行运行时，数据库资源竞争就可能产生死锁。

官方特别强调：

**数据库设计人员和开发人员都必须提前考虑死锁问题，而不是等死锁发生后再处理。**

### **1. 数据库设计阶段就要考虑死锁**

例如：

两个 Worker 同时更新两条记录。

```
Worker A：
先锁定账户 1
再等待账户 2

Worker B：
先锁定账户 2
再等待账户 1
```

两个 Worker 相互等待，就产生了死锁。

解决思路：

- 尽可能统一访问数据的顺序。
- 优化数据库索引。
- 减少事务持锁时间。
- 避免不必要的资源竞争。

### **2. 管理表也可能产生死锁**

官方特别指出：

不要只关注业务表。

以下管理表也可能成为热点：

- 日志表。
- 控制表。
- 锁管理表。

例如：

100 个 Worker 同时更新一张 Batch 日志表，可能造成严重的锁竞争。

### **3. 必须进行真实压力测试**

有些问题在小数据量下根本发现不了。

例如：

10 个 Worker 没问题，但 100 个 Worker 可能产生大量锁竞争。

因此必须使用真实规模的数据进行压力测试。

### **4. 遇到死锁应该具备等待和重试机制**

官方建议：

数据库出现死锁时，不要所有情况都直接让整个 Job 失败。

可以针对特定数据库错误码，增加等待和重试机制。

例如：

```
执行数据库更新
      |
      ↓
发生死锁？
      |
   ┌──┴──┐
   |     |
  否     是
   |     |
继续   等待一段时间
         |
         ↓
       重新执行
```

当然，重试必须有次数限制，并且要保证重试操作不会造成重复业务处理。

# **七、参数传递与校验（Parameter Passing and Validation）**

这一节主要讲：分区架构应该尽可能对业务开发人员透明。

也就是说：

业务开发人员不应该自己操心太多分区管理的事情。

架构层应该自动完成：

1. Worker 启动前获取分区参数。
2. 校验分区参数是否合法。
3. 将参数传递给 Worker。
4. Worker 根据参数执行任务。

### **1. 分区参数必须校验**

例如：

总数据范围是：

```
1 ~ 1000000
```

现在配置了三个分区：

```
分区1：1 ~ 300000
分区2：300001 ~ 600000
分区3：700001 ~ 1000000
```

你发现问题了吗？

600001 ~ 699999 这部分数据没有任何分区负责。

这就是分区之间存在缺口（Gap）。

官方要求：

- 所有分区必须覆盖完整的数据范围。
- 分区之间不能存在缺口。
- 如果涉及数据库物理分区，还需要考虑一个逻辑分区是否跨越多个数据库分区。

### **2. 还需要考虑分区任务的汇总与异常**

例如：

一个 Job 被拆分为 10 个 Worker。

其中 9 个成功，1 个失败。

这时候需要明确：

- 是否必须等待全部 Worker 完成，才能进入下一个 Step？
- 如果其中一个 Worker 失败，整个 Job 是否失败？
- 失败的 Worker 能否单独重新执行？
- 已经成功的 Worker 是否需要重新执行？

这些问题都应该在架构设计阶段明确，而不是等生产环境出问题再决定。

# **八、整篇文档的核心总结**

如果只记住这篇文档的重点，我建议记住下面这些内容。

**Spring Batch Architecture 核心知识地图**

**1. 架构分层**

Application、Batch Core、Infrastructure。

**2. 基本设计原则**

减少 I/O、减少重复计算、保证数据质量、提前压力测试。

**3. 批处理策略**

离线处理、在线并发、并行处理、分区处理。

**4. 并发控制**

乐观锁、悲观锁、事务提交、资源管理。

**5. 分区设计**

固定范围、关键字段、View、状态字段、文件、Hash。

**6. 稳定性保障**

死锁预防、重试、分区校验、失败恢复。

## **九、结合实际 Spring Batch 开发，我认为最值得关注的五个问题**

如果你要将这篇文档应用到银行级批处理系统，我建议重点研究：

| 优先级 | 需要研究的问题 | 关键原因 |
| --- | --- | --- |
| 1 | Chunk 与事务提交 | 决定数据一致性和失败恢复 |
| 2 | 并行处理与分区处理 | 决定大数据量处理效率 |
| 3 | 数据库锁与死锁 | 决定生产环境稳定性 |
| 4 | Restart 与异常恢复 | 决定任务失败后如何继续 |
| 5 | I/O 与 SQL 优化 | 决定整体处理性能 |

特别是你在使用 Oracle 和 Spring Batch 时，建议重点理解：

- Chunk Size 并不等于线程数。
- 多线程执行时，事务边界和数据读取行为需要特别关注。
- 分区处理和多线程 Chunk 不是同一种并发模型。
- 数据库锁竞争可能导致死锁，即使每个 Worker 处理不同的业务数据，也需要关注共享索引和管理表。
- 任务重启必须考虑业务数据是否已经提交，不能只依赖 Spring Batch 的执行状态
