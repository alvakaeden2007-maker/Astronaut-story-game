// A hinged door: the actor sits on the hinge, Pivot swings, DoorMesh hangs off Pivot (offset so a
// mesh modelled anywhere in the house still turns about the hinge - the house importer sets this
// up). Press E to open / close. Set RequiredFlag to keep it locked until the story sets that flag.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StoryInteractable.h"
#include "StoryDoor.generated.h"

class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnDoorEvent, class AStoryDoor*, Door);

UCLASS()
class STORYGAME_API AStoryDoor : public AActor, public IStoryInteractable
{
	GENERATED_BODY()

public:
	AStoryDoor();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Door")
	TObjectPtr<USceneComponent> Pivot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Door")
	TObjectPtr<UStaticMeshComponent> DoorMesh;

	/** How far it swings open, degrees (sign = direction). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	float OpenYaw = 90.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	float OpenSpeed = 4.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	bool bStartOpen = false;

	/** Locked until this story flag is set (leave empty for an unlocked door). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	FName RequiredFlag;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	FText OpenPrompt = NSLOCTEXT("Story", "DoorOpen", "Open");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	FText ClosePrompt = NSLOCTEXT("Story", "DoorClose", "Close");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	FText LockedPrompt = NSLOCTEXT("Story", "DoorLocked", "Locked");

	/** For sounds / subtitles ("It's locked."). */
	UPROPERTY(BlueprintAssignable, Category = "Door")
	FOnDoorEvent OnTriedLocked;

	UPROPERTY(BlueprintAssignable, Category = "Door")
	FOnDoorEvent OnOpened;

	UPROPERTY(BlueprintAssignable, Category = "Door")
	FOnDoorEvent OnClosed;

	UFUNCTION(BlueprintCallable, Category = "Door")
	void SetOpen(bool bOpen);

	UFUNCTION(BlueprintPure, Category = "Door")
	bool IsOpen() const { return bIsOpen; }

	UFUNCTION(BlueprintPure, Category = "Door")
	bool IsLocked() const;

	virtual void Interact_Implementation(AActor* InstigatorActor) override;
	virtual FText GetInteractPrompt_Implementation() const override;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	bool bIsOpen = false;
	float Alpha = 0.f;
};
