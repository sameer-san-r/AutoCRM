create database if not exists car_dealership_crm;

use car_dealership_crm;

create table if not exists users (
  user_id int auto_increment primary key,
  username varchar(50) not null unique,
  password_hash varchar(255) not null,
  role enum('admin','customer') not null,
  customer_id int null,
  created_at timestamp not null default current_timestamp,
  foreign key (customer_id) references customer(customer_id) on delete set null
);

create table if not exists page_views (
  view_id bigint auto_increment primary key,
  path varchar(200) not null,
  ip varchar(45),
  user_agent varchar(255),
  viewed_at timestamp not null default current_timestamp
);

create table customer (
  customer_id int auto_increment primary key,
  name varchar(100) not null,
  phone varchar(15) not null,
  email varchar(120),
  car_model_interest varchar(50),
  budget decimal(12,2),
  lead_status enum('new','contacted','interested','test_drive_scheduled','purchased','lost')
    not null default 'new',
  created_at timestamp not null default current_timestamp,
  unique key uq_customer_phone (phone)
);

create table test_drive_booking (
  testdrive_id int auto_increment primary key,
  customer_id int not null,
  scheduled_at datetime not null,
  status enum('scheduled','completed','cancelled')
    not null default 'scheduled',
  created_at timestamp not null default current_timestamp,
  constraint fk_testdrive_customer
    foreign key (customer_id) references customer(customer_id)
    on delete cascade
);

create table feedback (
  feedback_id int auto_increment primary key,
  customer_id int not null,
  rating tinyint not null,
  comments varchar(255),
  created_at timestamp not null default current_timestamp,
  constraint chk_feedback_rating check (rating between 1 and 5),
  constraint fk_feedback_customer
    foreign key (customer_id) references customer(customer_id)
    on delete cascade
);

create table chatbot (
  faq_id int auto_increment primary key,
  keyword varchar(50) not null,
  answer varchar(255) not null,
  created_at timestamp not null default current_timestamp
);