import { Favorite } from "./entity/favorite.entity";
import { FavoriteController } from "./controller/favorite.controller";
import { MovieRecordController } from "./controller/movie-record.controller";
import { FavoriteService } from "./service/favorite.service";
import { MovieRecordService } from "./service/movie-record.service";
import { Module } from "@nestjs/common";
import { ConfigModule, ConfigService } from "@nestjs/config";
import { TypeOrmModule } from "@nestjs/typeorm";
import { Member } from "./entity/member.entity";
import { Rating } from "./entity/rating.entity";
import { MemberController } from "./controller/member.controller";
import { RatingController } from "./controller/rating.controller";
import { MemberService } from "./service/member.service";
import { RatingService } from "./service/rating.service";
import { JwtModule } from "@nestjs/jwt";
import { jwtOptions } from "./auth/jwt-options";
import { AuthGuard } from "./auth/auth.guard";
import { AuthController } from "./controller/auth.controller";
import { AuthService } from "./service/auth.service";
import { databaseOptions, environmentFiles, validateEnvironment } from "./config/environment";

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
      envFilePath: environmentFiles(),
      validate: validateEnvironment,
    }),
    JwtModule.registerAsync({
      global: true,
      inject: [ConfigService],
      useFactory: jwtOptions,
    }),
    TypeOrmModule.forRootAsync({
      inject: [ConfigService],
      useFactory: databaseOptions,
    }),
    TypeOrmModule.forFeature([Member, Rating, Favorite]),
  ],
  controllers: [
    AuthController,
    MemberController,
    RatingController,
    FavoriteController,
    MovieRecordController,
  ],
  providers: [
    AuthService,
    AuthGuard,
    MemberService,
    RatingService,
    FavoriteService,
    MovieRecordService,
  ],
})
export class AppModule {}
