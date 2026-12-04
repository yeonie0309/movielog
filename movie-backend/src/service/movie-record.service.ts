import { Injectable } from "@nestjs/common";
import { DataSource } from "typeorm";
import { Member } from "../entity/member.entity";
import { Rating } from "../entity/rating.entity";
import { Favorite } from "../entity/favorite.entity";
import { CreateMovieRecordDto } from "../dto/create-movie-record.dto";
import { MovieRecordResponseDto } from "../dto/movie-record-response.dto";
import { RatingResponseDto } from "../dto/rating-response.dto";
import { FavoriteResponseDto } from "../dto/favorite-response.dto";

@Injectable()
export class MovieRecordService {
  constructor(private readonly dataSource: DataSource) {}

  create(
    memberId: number,
    dto: CreateMovieRecordDto,
  ): Promise<MovieRecordResponseDto> {
    return this.dataSource.transaction(async (manager) => {
      // Every read and write uses this transaction's manager and connection.
      const ratings = manager.getRepository(Rating);
      const favorites = manager.getRepository(Favorite);
      // FK and UNIQUE constraints are authoritative, including concurrent requests.
      // Use the transaction manager for both writes; a second-write error rolls back
      // the first. HttpExceptionFilter maps MySQL 1452/1062 without exposing SQL.
      const member = { memberId } as Member;
      const rating = await ratings.save(
        ratings.create({
          member,
          movieId: dto.movieId,
          score: dto.score,
          comment: dto.comment ?? null,
        }),
      );
      const favorite = dto.addToFavorites
        ? await favorites.save(
            favorites.create({ member, movieId: dto.movieId }),
          )
        : null;
      // Errors propagate out of the callback so both writes roll back together.
      return {
        rating: RatingResponseDto.from(rating),
        favorite: favorite ? FavoriteResponseDto.from(favorite) : null,
      };
    });
  }
}
